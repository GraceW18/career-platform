from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from accounts.models import JobSeekerProfile, RecruiterProfile
from applications.models import Application
from jobs.models import JobPosting
from .models import Conversation, Message


class MessagingTests(TestCase):
    def setUp(self):
        users = get_user_model()
        self.recruiter_user = users.objects.create_user(username="recruiter")
        self.recruiter = RecruiterProfile.objects.create(user=self.recruiter_user, company_name="Acme")
        self.candidate_user = users.objects.create_user(username="candidate")
        self.candidate = JobSeekerProfile.objects.create(user=self.candidate_user)
        self.other = users.objects.create_user(username="other")
        self.private = JobSeekerProfile.objects.create(user=self.other, privacy_level="private")
        self.new_url = reverse("messaging:new")

    def send(self, **extra):
        self.client.force_login(self.recruiter_user)
        data = {"candidate": self.candidate.pk, "body": "Hello, let's discuss a role."}
        data.update(extra)
        return self.client.post(self.new_url, data)

    def test_send_reply_and_inbox(self):
        response = self.send(sender=self.other.pk)
        thread = Conversation.objects.get()
        url = reverse("messaging:conversation", args=[thread.pk])
        self.assertRedirects(response, url)
        self.assertEqual(Message.objects.get().sender, self.recruiter_user)
        self.client.force_login(self.candidate_user)
        self.assertContains(self.client.get(reverse("messaging:inbox")), "recruiter")
        self.assertContains(self.client.get(url), "Hello, let&#x27;s discuss a role.")
        self.assertRedirects(self.client.post(url, {"body": "I'm interested!"}), url)
        self.assertEqual(Message.objects.last().sender, self.candidate_user)
        self.client.force_login(self.recruiter_user)
        self.assertContains(self.client.get(url), "I&#x27;m interested!")
        self.assertContains(self.client.get(reverse("messaging:inbox")), "candidate")

    def test_repeated_contact_reuses_conversation(self):
        self.send()
        self.send(body="Following up")
        self.assertEqual(Conversation.objects.count(), 1)
        self.assertEqual(Message.objects.count(), 2)

    def test_outsider_cannot_read_or_reply(self):
        self.send()
        url = reverse("messaging:conversation", args=[Conversation.objects.get().pk])
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.post(url, {"body": "Intrusion"}).status_code, 404)
        self.assertEqual(Message.objects.count(), 1)
        self.assertEqual(list(self.client.get(reverse("messaging:inbox")).context["conversations"]), [])

    def test_candidates_cannot_initiate_conversations(self):
        self.client.force_login(self.candidate_user)
        self.assertEqual(self.client.get(self.new_url).status_code, 403)
        self.assertEqual(self.client.post(self.new_url, {"candidate": self.candidate.pk, "body": "Hi"}).status_code, 403)

    def test_private_non_applicant_cannot_be_contacted(self):
        response = self.send(candidate=self.private.pk)
        self.assertEqual(response.status_code, 404)
        self.assertFalse(Message.objects.exists())
        self.assertNotContains(self.client.get(self.new_url), 'value="%s"' % self.private.pk)

    def test_private_applicant_can_be_contacted_by_posting_owner(self):
        posting = JobPosting.objects.create(recruiter=self.recruiter, title="Developer")
        Application.objects.create(job_seeker=self.private, job_posting=posting)
        self.assertEqual(self.send(candidate=self.private.pk).status_code, 302)
        self.assertEqual(Conversation.objects.get().candidate, self.private)
        another = RecruiterProfile.objects.create(user=get_user_model().objects.create_user(username="second"), company_name="Other")
        self.client.force_login(another.user)
        self.assertEqual(self.client.post(self.new_url, {"candidate": self.private.pk, "body": "Hi"}).status_code, 404)

    def test_invalid_messages_are_not_saved(self):
        for body in ["", "   ", "x" * 5001]:
            self.assertEqual(self.send(body=body).status_code, 200)
        self.assertFalse(Conversation.objects.exists())
        self.send()
        url = reverse("messaging:conversation", args=[Conversation.objects.get().pk])
        self.assertEqual(self.client.post(url, {"body": " "}).status_code, 200)
        self.assertEqual(Message.objects.count(), 1)

    def test_invalid_candidate_input(self):
        for candidate in ["", "bad", "999999"]:
            self.assertIn(self.send(candidate=candidate).status_code, [200, 404])
        self.assertFalse(Message.objects.exists())

    def test_anonymous_requests_require_login(self):
        self.send()
        self.client.logout()
        for url in [reverse("messaging:inbox"), self.new_url, reverse("messaging:conversation", args=[Conversation.objects.get().pk])]:
            self.assertEqual(self.client.get(url).status_code, 302)
            self.assertEqual(self.client.post(url, {"body": "Hi"}).status_code, 302)

    def test_candidate_shortcut_and_message_escaping(self):
        self.send(body="<script>alert('hello')</script>")
        self.assertContains(self.client.get(reverse("candidates_page")), self.new_url + "?candidate=" + str(self.candidate.pk))
        self.assertContains(self.client.get(self.new_url, {"candidate": self.candidate.pk}), 'value="%s" selected' % self.candidate.pk)
        response = self.client.get(reverse("messaging:conversation", args=[Conversation.objects.get().pk]))
        self.assertContains(response, "&lt;script&gt;")
        self.assertNotContains(response, "<script>")

    def test_unread_badge_and_inbox_preview(self):
        self.send(body="A new opportunity")
        self.send(body="Can we arrange an interview?")
        self.client.force_login(self.candidate_user)
        response = self.client.get(reverse("messaging:inbox"))
        self.assertEqual(response.context["unread_message_count"], 2)
        self.assertEqual(response.context["conversations"][0].unread_count, 2)
        self.assertContains(response, "2 unread messages")
        self.assertContains(response, "conversation-unread")
        self.assertContains(response, "Can we arrange an interview?")
        self.assertEqual(self.client.get(reverse("home")).context["unread_message_count"], 2)
        self.assertEqual(Message.objects.filter(is_read=True).count(), 0)
        self.client.force_login(self.recruiter_user)
        self.assertEqual(self.client.get(reverse("messaging:inbox")).context["unread_message_count"], 0)

    def test_opening_conversation_clears_only_incoming_unread_messages(self):
        self.send()
        thread = Conversation.objects.get()
        url = reverse("messaging:conversation", args=[thread.pk])
        self.client.force_login(self.candidate_user)
        response = self.client.get(url)
        self.assertEqual(response.context["unread_message_count"], 0)
        self.assertTrue(Message.objects.get().is_read)
        self.client.post(url, {"body": "Thank you"})
        reply = Message.objects.last()
        self.assertFalse(reply.is_read)
        self.client.force_login(self.recruiter_user)
        self.assertEqual(self.client.get(reverse("home")).context["unread_message_count"], 1)
        self.client.get(url)
        reply.refresh_from_db()
        self.assertTrue(reply.is_read)

    def test_reading_one_conversation_preserves_other_notifications(self):
        self.send()
        first_thread = Conversation.objects.get()
        second_recruiter = RecruiterProfile.objects.create(
            user=get_user_model().objects.create_user(username="second"), company_name="Other"
        )
        second_thread = Conversation.objects.create(recruiter=second_recruiter, candidate=self.candidate)
        message = Message.objects.create(conversation=second_thread, sender=second_recruiter.user, body="Another role")
        self.client.force_login(self.candidate_user)
        self.client.get(reverse("messaging:conversation", args=[first_thread.pk]))
        message.refresh_from_db()
        self.assertFalse(message.is_read)
        self.assertEqual(self.client.get(reverse("messaging:inbox")).context["unread_message_count"], 1)

    def test_outsiders_cannot_clear_or_see_notifications(self):
        self.send()
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(reverse("messaging:inbox")).context["unread_message_count"], 0)
        self.assertEqual(self.client.get(reverse("messaging:conversation", args=[Conversation.objects.get().pk])).status_code, 404)
        self.assertFalse(Message.objects.get().is_read)
        self.client.logout()
        self.assertEqual(self.client.get(reverse("home")).context["unread_message_count"], 0)
