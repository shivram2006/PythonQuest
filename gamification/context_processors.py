from .models import LearningStreak
from .services import get_level_info


def student_hud_context(request):
    """Provide global gamification HUD data (XP, level, streak) for authenticated students."""
    if not request.user.is_authenticated:
        return {}
    profile = getattr(request.user, 'profile', None)
    total_xp = profile.total_xp if profile else 0
    level_info = get_level_info(total_xp)
    streak_obj = LearningStreak.objects.filter(user=request.user).first()
    return {
        'hud_profile': profile,
        'hud_level': level_info,
        'hud_streak': streak_obj.current_streak if streak_obj else 0,
    }
