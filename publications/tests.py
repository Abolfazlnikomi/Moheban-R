from datetime import timedelta
from io import StringIO
from tempfile import TemporaryDirectory

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from site_ui.jalali import jalali_display

from .forms import IssueForm
from .models import (Article, ArticleCategory, ArticleComment, ArticleRating, ArticleTag, MagazineProfile,
                     NewsletterSubscription, Publication)


class MagazineTests(TestCase):
    def setUp(self):
        self.issue = Publication.objects.create(number=12, title='Autumn issue', edition='پاییز',
                                               description='Editorial', published=True,
                                               published_at=timezone.now() - timedelta(days=2))
        self.category = ArticleCategory.objects.create(name='Interview')
        self.tag = ArticleTag.objects.create(name='History')
        self.article = Article.objects.create(issue=self.issue, category=self.category, published=True,
                                              title='Oral history', body='<p><strong>Sample text</strong></p>')
        self.article.tags.add(self.tag)
        self.reader = get_user_model().objects.create_user(username='reader', email='reader@example.org')

    def test_archive_search_and_unpublished_content(self):
        future = Publication.objects.create(number=13, title='Future issue', published=True,
                                           published_at=timezone.now() + timedelta(days=1))
        hidden = Article.objects.create(issue=future, category=self.category, published=True, title='Secret')
        draft = Article.objects.create(issue=self.issue, category=self.category, title='Draft title')
        year = jalali_display(timezone.localtime(self.issue.published_at).date())[:4]
        result = self.client.get(reverse('publications:list'), {'year': year, 'number': 12})
        self.assertContains(result, self.issue.title)
        self.assertNotContains(result, future.title)
        self.assertContains(self.client.get(self.issue.get_absolute_url()), self.article.title)
        self.assertNotContains(self.client.get(self.issue.get_absolute_url()), draft.title)
        self.assertContains(self.client.get(reverse('publications:articles'), {'q': 'Sample', 'tag': self.tag.name}),
                            self.article.title)
        self.assertEqual(self.client.get(hidden.get_absolute_url()).status_code, 404)
        self.assertEqual(self.client.get(draft.get_absolute_url()).status_code, 404)

    def test_profile_and_authorized_pdf(self):
        MagazineProfile.objects.create(name='نشریهٔ نمونه', frequency='ماهانه', editor='سردبیر نمونه')
        self.assertContains(self.client.get(reverse('publications:about')), 'ماهانه')
        with TemporaryDirectory() as directory, override_settings(PUBLICATION_PDF_ROOT=directory):
            fixture = b'%PDF-1.7 content'
            self.issue.pdf = SimpleUploadedFile('issue.pdf', fixture, content_type='application/pdf')
            self.issue.full_clean()
            self.issue.save()
            url = reverse('publications:pdf', args=[self.issue.pk])
            result = self.client.get(url)
            self.assertEqual(b''.join(result.streaming_content), fixture)
            result.close()
            self.issue.published = False
            self.issue.save()
            self.assertEqual(self.client.get(url).status_code, 404)

    def test_issue_form_and_article_workspace(self):
        form = IssueForm(data={'title': 'New issue', 'description': '<p>Editorial</p>', 'published': True,
                               'is_public': True, 'published_at': timezone.now()})
        self.assertIn('number', form.errors)
        self.client.force_login(get_user_model().objects.create_superuser(username='editor'))
        url = reverse('staff_panel:publications_article_add', args=[self.issue.pk])
        self.assertContains(self.client.get(url), 'django_ckeditor_5')
        response = self.client.post(url, {'title': 'New article', 'body': '<p>Editorial</p>',
                                          'category': self.category.pk, 'position': 1, 'published': 'on'})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(self.issue.articles.filter(title='New article').exists())

    def test_moderation_and_one_rating_per_reader(self):
        args = (self.issue.pk, self.article.pk)
        comment = reverse('publications:comment', args=args)
        rate = reverse('publications:rate', args=args)
        self.assertEqual(self.client.post(comment, {'body': 'First note'}).status_code, 302)
        self.assertFalse(ArticleComment.objects.exists())
        self.client.force_login(self.reader)
        self.assertContains(self.client.get(self.article.get_absolute_url()), 'django_ckeditor_5')
        self.assertRedirects(self.client.post(comment, {'body': '<p><strong>First note</strong></p>'}),
                             self.article.get_absolute_url())
        self.assertNotContains(self.client.get(self.article.get_absolute_url()), '<strong>First note</strong>')
        ArticleComment.objects.update(approved=True)
        self.assertContains(self.client.get(self.article.get_absolute_url()), '<strong>First note</strong>')
        for score in [4, 5]:
            self.assertEqual(self.client.post(rate, {'score': score}).status_code, 302)
        self.assertEqual(ArticleRating.objects.get().score, 5)
        self.client.post(rate, {'score': 6})
        self.assertEqual(ArticleRating.objects.get().score, 5)

    @override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
    def test_newsletter_opt_in_delivery_and_unsubscribe(self):
        self.client.force_login(self.reader)
        subscription_url = reverse('publications:subscription')
        self.assertRedirects(self.client.post(subscription_url, {'action': 'join'}), reverse('publications:newsletter'))
        NewsletterSubscription.objects.update(created_at=self.issue.published_at)
        for _ in range(2):
            call_command('send_magazine_newsletter', site_url='https://example.org', stdout=StringIO())
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [self.reader.email])
        self.assertIn(self.issue.get_absolute_url(), mail.outbox[0].body)
        self.client.post(subscription_url, {'action': 'leave'})
        self.assertFalse(NewsletterSubscription.objects.exists())
