from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.views.static import serve


@login_required
def media_protegida(request, path):
    """Entrega arquivos de mídia somente a usuários autenticados."""
    return serve(request, path, document_root=settings.MEDIA_ROOT, show_indexes=False)
