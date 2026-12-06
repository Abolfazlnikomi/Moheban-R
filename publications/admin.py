from django.contrib import admin

from dorm_heiat.admin import EditorialAdmin
from .forms import IssueForm
from .models import Article, ArticleCategory, ArticleComment, ArticleTag, MagazineProfile, Publication


@admin.register(Publication)
class IssueAdmin(EditorialAdmin):
    form = IssueForm
    list_display = ('title', 'number', 'published', 'published_at')
    search_fields = ('title', 'number', 'edition')


@admin.register(MagazineProfile)
class MagazineProfileAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return super().has_add_permission(request) and not MagazineProfile.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    list_display = ('title', 'issue', 'category', 'published')
    list_filter = ('published', 'category', 'issue')
    search_fields = ('title', 'body', 'author')
    filter_horizontal = ('tags',)


@admin.register(ArticleCategory, ArticleTag)
class TaxonomyAdmin(admin.ModelAdmin):
    search_fields = ('name',)


@admin.register(ArticleComment)
class ArticleCommentAdmin(admin.ModelAdmin):
    list_display = ('article', 'author', 'approved', 'created_at')
    list_filter = ('approved',)
    readonly_fields = ('article', 'author', 'body', 'created_at')

    def has_add_permission(self, request):
        return False
