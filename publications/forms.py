from django import forms

from dorm_heiat.admin import UnitContentForm

from .models import ArticleComment, Publication


class IssueForm(UnitContentForm):
    class Meta:
        model = Publication
        fields = ('title', 'number', 'edition', 'summary', 'description', 'pdf',
                  'published', 'published_at', 'is_public', 'units')
        widgets = {'pdf': forms.FileInput(attrs={'accept': 'application/pdf'})}

    def clean(self):
        data = super().clean()
        if data.get('published') and data.get('number') is None and (
            not self.instance.pk or not self.instance.published or self.instance.number is not None
        ):
            self.add_error('number', 'برای انتشار شمارهٔ مسلسل را وارد کنید.')
        return data


class CommentForm(forms.ModelForm):
    class Meta:
        model = ArticleComment
        fields = ('body',)


class RatingForm(forms.Form):
    score = forms.TypedChoiceField(label='امتیاز شما', choices=[(score, score) for score in range(1, 6)],
                                   coerce=int)
