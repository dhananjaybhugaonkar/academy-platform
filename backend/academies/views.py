from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, render

from .models import Academy, Membership


@login_required
def academy_list(request):
    academies = Academy.objects.for_user(request.user)
    return render(request, 'academies/list.html', {'academies': academies})


@login_required
def academy_detail(request, pk):
    # "Not found" is the answer for both a missing academy and somebody else's,
    # so nobody can learn which academies exist by guessing numbers.
    academy = get_object_or_404(Academy.objects.for_user(request.user), pk=pk)
    members = (
        Membership.objects.visible_to(request.user)
        .filter(academy=academy)
        .select_related('user')
    )
    return render(
        request,
        'academies/detail.html',
        {
            'academy': academy,
            'members': members,
            'can_manage': Academy.objects.managed_by(request.user).filter(pk=pk).exists(),
        },
    )
