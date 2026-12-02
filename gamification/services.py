from datetime import timedelta
from django.conf import settings
from django.db import transaction
from django.utils import timezone

from accounts.models import StudentProfile
from .models import (
    Achievement,
    DailyActivityLog,
    DailyMission,
    LearningStreak,
    StudentAchievement,
    StudentDailyMission,
    StudentLevel,
    XPTransaction,
)


def get_level_info(total_xp: int) -> dict:
    """Compute current level, next level, and progress percentage from StudentLevel."""
    levels = list(StudentLevel.objects.order_by('min_xp'))
    if not levels:
        return {
            'level_number': 1,
            'level_name': 'Python Beginner',
            'badge_icon': '🐍',
            'current_xp': total_xp,
            'next_level_xp': 100,
            'xp_to_next': max(0, 100 - total_xp),
            'progress_pct': min(100, int((total_xp / 100) * 100)),
        }

    current = levels[0]
    next_lvl = None
    for idx, lvl in enumerate(levels):
        if total_xp >= lvl.min_xp:
            current = lvl
            next_lvl = levels[idx + 1] if idx + 1 < len(levels) else None

    if next_lvl:
        span = max(1, next_lvl.min_xp - current.min_xp)
        gained = max(0, total_xp - current.min_xp)
        pct = min(100, int((gained / span) * 100))
        xp_to_next = max(0, next_lvl.min_xp - total_xp)
        next_xp = next_lvl.min_xp
    else:
        pct = 100
        xp_to_next = 0
        next_xp = current.min_xp

    return {
        'level_number': current.level_number,
        'level_name': current.name,
        'badge_icon': current.badge_icon,
        'current_xp': total_xp,
        'next_level_xp': next_xp,
        'xp_to_next': xp_to_next,
        'progress_pct': pct,
    }


def award_xp(
    user,
    amount_key: str | None = None,
    custom_amount: int | None = None,
    source_type: str = 'activity',
    source_id: str = '',
    description: str = 'Learning activity',
) -> dict:
    """
    Award XP atomically and prevent duplicate rewards for the same (user, source_type, source_id).
    """
    if custom_amount is not None:
        amount = int(custom_amount)
    else:
        rules = getattr(settings, 'PYQUEST_XP_RULES', {})
        amount = int(rules.get(amount_key, 10))

    if amount <= 0:
        return {'xp_awarded': 0, 'level_up': None}

    with transaction.atomic():
        if source_id:
            if XPTransaction.objects.filter(user=user, source_type=source_type, source_id=str(source_id)).exists():
                return {'xp_awarded': 0, 'level_up': None, 'duplicate': True}

        XPTransaction.objects.create(
            user=user,
            amount=amount,
            source_type=source_type,
            source_id=str(source_id),
            description=description[:255],
        )

        profile, _ = StudentProfile.objects.select_for_update().get_or_create(user=user)
        old_level = profile.current_level
        profile.total_xp += amount
        lvl_info = get_level_info(profile.total_xp)
        profile.current_level = lvl_info['level_number']
        profile.save(update_fields=['total_xp', 'current_level', 'updated_at'])

        today = timezone.localdate()
        log, _ = DailyActivityLog.objects.get_or_create(user=user, activity_date=today)
        log.xp_earned += amount
        log.save(update_fields=['xp_earned'])

        level_up = None
        if profile.current_level > old_level:
            level_up = {
                'new_level': profile.current_level,
                'level_name': lvl_info['level_name'],
                'badge_icon': lvl_info['badge_icon'],
            }

        return {'xp_awarded': amount, 'total_xp': profile.total_xp, 'level_up': level_up}


def unlock_achievement(user, slug: str) -> dict | None:
    """Unlock an achievement once per student and award its XP bonus."""
    ach = Achievement.objects.filter(slug=slug).first()
    if not ach:
        return None
    obj, created = StudentAchievement.objects.get_or_create(user=user, achievement=ach)
    if not created:
        return None
    if ach.xp_reward > 0:
        award_xp(
            user,
            custom_amount=ach.xp_reward,
            source_type='achievement',
            source_id=slug,
            description=f'Unlocked badge: {ach.name}',
        )
    return {
        'slug': ach.slug,
        'name': ach.name,
        'description': ach.description,
        'icon': ach.icon,
        'xp_reward': ach.xp_reward,
    }


def record_learning_activity(user) -> dict:
    """
    Record meaningful daily learning activity (not just login), update streak,
    award daily streak bonus XP once per day, and check 7-day streak badge.
    """
    today = timezone.localdate()
    streak, _ = LearningStreak.objects.get_or_create(user=user)
    log, _ = DailyActivityLog.objects.get_or_create(user=user, activity_date=today)
    log.actions_count += 1
    log.save(update_fields=['actions_count'])

    streak_updated = False
    if streak.last_activity_date != today:
        if streak.last_activity_date == today - timedelta(days=1):
            streak.current_streak += 1
        else:
            streak.current_streak = 1
        if streak.current_streak > streak.longest_streak:
            streak.longest_streak = streak.current_streak
        streak.last_activity_date = today
        streak.save()
        streak_updated = True

        award_xp(
            user,
            amount_key='daily_streak_bonus',
            source_type='daily_streak',
            source_id=today.isoformat(),
            description=f'Daily learning streak ({streak.current_streak} days)',
        )

        if streak.current_streak >= 7:
            unlock_achievement(user, 'seven_day_streak')

    return {
        'current_streak': streak.current_streak,
        'longest_streak': streak.longest_streak,
        'streak_updated': streak_updated,
    }


def update_daily_mission_progress(user, mission_type: str, increment: int = 1):
    """Advance today's daily missions matching mission_type."""
    today = timezone.localdate()
    missions = DailyMission.objects.filter(mission_type=mission_type, is_active=True)
    for mission in missions:
        sdm, _ = StudentDailyMission.objects.get_or_create(
            user=user, mission=mission, mission_date=today
        )
        if sdm.is_completed:
            continue
        sdm.progress_count = min(mission.target_count, sdm.progress_count + increment)
        if sdm.progress_count >= mission.target_count:
            sdm.is_completed = True
            sdm.completed_at = timezone.now()
            award_xp(
                user,
                custom_amount=mission.xp_reward,
                source_type='daily_mission',
                source_id=f'{mission.code}:{today.isoformat()}',
                description=f'Daily Mission: {mission.title}',
            )
        sdm.save()
