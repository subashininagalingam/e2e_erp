"""Round 8: Technical Intern role (My Tasks only), tri-colour Errors2Experts wordmark, sidebar scroll persistence."""
from accounts.models import User
from core import roles as R
from core.branding import brand_html, brand_rl
from taskboard.models import Task

from .base import PASSWORD, ERPTestCase


class TechInternTests(ERPTestCase):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.ti = User.objects.create_user("ti1", "ti1@example.com", PASSWORD, role=R.TECH_INTERN)

    def test_role_exists_and_is_staff_without_team_tasks(self):
        self.assertEqual(dict(R.CHOICES)[R.TECH_INTERN], "Technical Intern")
        self.assertIn(R.TECH_INTERN, R.STAFF)
        self.assertNotIn(R.TECH_INTERN, R.TEAM_TASK_VIEWERS)

    def test_menu_has_my_tasks_and_other_pages_but_not_team_tasks(self):
        self.login(self.ti)
        r = self.client.get("/")
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, 'href="/tasks/"')
        self.assertContains(r, 'href="/hr/me/"')
        self.assertNotContains(r, 'href="/tasks/team/"')

    def test_other_pages_work(self):
        self.login(self.ti)
        for url in ("/hr/me/", "/hr/requests/", "/tasks/"):
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_team_tasks_redirects_to_my_tasks(self):
        self.login(self.ti)
        r = self.client.get("/tasks/team/")
        self.assertEqual(r.status_code, 302)
        self.assertEqual(r["Location"], "/tasks/")

    def test_others_still_see_team_tasks(self):
        self.login(self.founder)
        self.assertEqual(self.client.get("/tasks/team/").status_code, 200)

    def test_founder_can_allocate_and_intern_sees_task(self):
        self.login(self.founder)
        r = self.client.post("/tasks/new/", {"title": "Intern job", "description": "", "assigned_to": str(self.ti.pk), "priority": "MEDIUM"})
        self.assertEqual(r.status_code, 302)
        self.assertTrue(Task.objects.filter(title="Intern job", assigned_to=self.ti).exists())
        for targets in R.LEAD_TASK_TARGETS.values():
            self.assertIn(R.TECH_INTERN, targets)
        self.login(self.ti)
        self.assertContains(self.client.get("/tasks/"), "Intern job")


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