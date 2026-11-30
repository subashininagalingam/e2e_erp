"""Round 8: Task Intern role (My Tasks only), tri-colour Errors2Experts wordmark, sidebar scroll persistence."""
from accounts.models import User
from core import roles as R
from core.branding import brand_html, brand_rl
from taskboard.models import Task

from .base import PASSWORD, ERPTestCase


class TaskInternTests(ERPTestCase):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.ti = User.objects.create_user("ti1", "ti1@example.com", PASSWORD, role=R.TASK_INTERN)

    def test_role_exists_and_is_task_only(self):
        self.assertEqual(dict(R.CHOICES)[R.TASK_INTERN], "Task Intern")
        self.assertIn(R.TASK_INTERN, R.STAFF)
        self.assertNotIn(R.TASK_INTERN, R.WORKFORCE)
        self.assertFalse(self.ti.track_attendance)

    def test_attendance_never_tracked(self):
        self.ti.track_attendance = True
        self.ti.save()
        self.ti.refresh_from_db()
        self.assertFalse(self.ti.track_attendance)

    def test_my_tasks_works_and_menu_has_only_tasks(self):
        self.login(self.ti)
        r = self.client.get("/tasks/")
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "/tasks/")
        for url in ("/hr/me/", "/hr/requests/", "/hr/my-payslips/", "/meetings/", "/admissions/"):
            self.assertNotContains(r, f'href="{url}"')

    def test_other_pages_redirect_to_my_tasks(self):
        self.login(self.ti)
        for url in ("/", "/hr/me/", "/hr/requests/", "/admissions/", "/invoices/"):
            r = self.client.get(url)
            self.assertEqual(r.status_code, 302, url)
            self.assertEqual(r["Location"], "/tasks/", url)

    def test_leads_and_founder_can_allocate_a_task(self):
        self.login(self.founder)
        r = self.client.post("/tasks/new/", {"title": "Intern job", "description": "", "assigned_to": str(self.ti.pk), "priority": "MEDIUM"})
        self.assertEqual(r.status_code, 302)
        self.assertTrue(Task.objects.filter(title="Intern job", assigned_to=self.ti).exists())
        for lead in R.LEAD_TASK_TARGETS.values():
            self.assertIn(R.TASK_INTERN, lead)

    def test_intern_sees_their_task(self):
        Task.objects.create(title="Mine", assigned_to=self.ti, assigned_by=self.founder)
        self.login(self.ti)
        self.assertContains(self.client.get("/tasks/"), "Mine")


class BrandTests(ERPTestCase):
    def test_helpers_colour_the_three_parts_and_escape(self):
        out = str(brand_html("<b>Errors2Experts</b>"))
        self.assertIn("&lt;b&gt;", out)
        for c in ("#D02828", "#F0C030", "#289830"):
            self.assertIn(c, out)
        self.assertIn('<font color="#F0C030">2</font>', brand_rl("Errors2Experts & Co"))
        self.assertIn("&amp;", brand_rl("A & B"))

    def test_pages_show_the_coloured_wordmark(self):
        self.assertContains(self.client.get("/accounts/login/"), "#289830")
        self.login(self.founder)
        r = self.client.get("/")
        self.assertContains(r, 'color:#D02828">Errors</span>')
        self.assertContains(r, "e2e.sidebar.scroll")


class SidebarStyleTests(ERPTestCase):
    def test_css_has_scrollbar_styling(self):
        css = open("static/css/app.css", encoding="utf-8").read()
        self.assertIn(".sidebar nav::-webkit-scrollbar-thumb", css)
        self.assertIn("scrollbar-width: thin", css)
        self.assertIn(".sidebar nav { padding: 10px 10px 24px; flex: 1 1 auto; min-height: 0; overflow-y: auto; }", css)