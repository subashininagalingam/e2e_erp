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
        self.assertContains(r, 'class="brand-two"')


class SidebarStyleTests(ERPTestCase):
    def test_css_has_scrollbar_styling(self):
        import re

        css = re.sub(r"\s+", "", open("static/css/app.css", encoding="utf-8").read())  # ignore formatting (a code formatter may reflow the file)
        self.assertIn(".sidebarnav::-webkit-scrollbar-thumb", css)
        self.assertIn("scrollbar-width:thin", css)
        self.assertIn("@keyframese2e-two-spin", css)
        self.assertIn(".sidebarnav{padding:10px10px24px;flex:11auto;min-height:0;overflow-y:auto;}", css)


class HRUserCreateTests(ERPTestCase):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.hr = User.objects.create_user("hr_u", "hr_u@example.com", PASSWORD, role=R.HR)

    def _post(self, username, role):
        return self.client.post("/accounts/users/new/", {
            "username": username, "first_name": "A", "last_name": "B", "email": f"{username}@example.com", "role": role, "phone": "9876500002",
            "date_of_birth": "1998-03-02", "designation": "X", "joining_date": "2025-01-10", "reports_to": str(self.founder.pk), "track_attendance": "on",
            "password1": "Str0ng#Passw0rd!", "password2": "Str0ng#Passw0rd!"})

    def test_hr_can_open_users_and_create_form(self):
        self.login(self.hr)
        self.assertEqual(self.client.get("/accounts/users/").status_code, 200)
        self.assertEqual(self.client.get("/accounts/users/new/").status_code, 200)
        self.assertContains(self.client.get("/"), "/accounts/users/")

    def test_hr_created_account_is_active_at_once_and_can_log_in(self):
        self.login(self.hr)
        self.assertEqual(self._post("newdev", R.DEVELOPER).status_code, 302)
        u = User.objects.get(username="newdev")
        self.assertEqual(u.approval_status, User.APPROVED)
        self.assertTrue(u.is_active)
        self.assertEqual(u.created_by_id, self.hr.pk)
        self.assertEqual(u.role, R.DEVELOPER)
        self.assertContains(self.client.get("/accounts/users/"), "newdev")

    def test_manager_created_account_still_waits_for_founder(self):
        self.login(self.manager)
        self._post("mgrdev", R.DEVELOPER)
        u = User.objects.get(username="mgrdev")
        self.assertEqual(u.approval_status, User.PENDING)
        self.assertFalse(u.is_active)

    def test_hr_cannot_create_founder_or_manager_or_approve(self):
        self.login(self.hr)
        for role in (R.FOUNDER, R.MANAGER):
            self._post("bad" + role.lower(), role)
            self.assertFalse(User.objects.filter(username="bad" + role.lower()).exists())
        self.assertEqual(self.client.get("/accounts/users/pending/").status_code, 403)


class HRUserPagesTests(ERPTestCase):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.hr = User.objects.create_user("hr_p", "hr_p@example.com", PASSWORD, role=R.HR)
        cls.dev = User.objects.create_user("dev_p", "dev_p@example.com", PASSWORD, role=R.DEVELOPER)

    def test_hr_sees_all_users_and_opens_an_ordinary_one(self):
        self.login(self.hr)
        r = self.client.get("/accounts/users/")
        self.assertContains(r, "dev_p")
        self.assertContains(r, "bde1")
        self.assertContains(r, f"/accounts/users/{self.dev.pk}/")
        self.assertNotContains(r, f'href="/accounts/users/{self.founder.pk}/"')
        self.assertEqual(self.client.get(f"/accounts/users/{self.dev.pk}/").status_code, 200)

    def test_hr_can_edit_but_not_delete_and_not_protected_accounts(self):
        self.login(self.hr)
        page = self.client.get(f"/accounts/users/{self.dev.pk}/")
        self.assertNotContains(page, "/delete/")
        for other in (self.founder, self.manager, self.hr):
            self.assertEqual(self.client.get(f"/accounts/users/{other.pk}/").status_code, 403, other.role)
        self.assertEqual(self.client.post(f"/accounts/users/{self.dev.pk}/delete/").status_code, 403)

    def test_hr_cannot_make_someone_founder_or_manager(self):
        self.login(self.hr)
        r = self.client.post(f"/accounts/users/{self.dev.pk}/", {"first_name": "D", "last_name": "P", "email": "dev_p@example.com", "role": R.MANAGER, "is_active": "on",
                                                                   "track_attendance": "on"})
        self.dev.refresh_from_db()
        self.assertEqual(self.dev.role, R.DEVELOPER)

    def test_hr_cannot_open_a_pending_account(self):
        self.dev.approval_status = User.PENDING
        self.dev.save()
        self.login(self.hr)
        self.assertEqual(self.client.get(f"/accounts/users/{self.dev.pk}/").status_code, 403)


class MobileShellTests(ERPTestCase):
    def test_pages_have_mobile_shell_and_pwa_markers(self):
        self.login(self.founder)
        r = self.client.get("/")
        for marker in ("viewport-fit=cover", 'rel="manifest"', 'id="bottomMenu"', 'class="bottom-nav', 'id="drawerBackdrop"', 'class="m-title'):
            self.assertContains(r, marker)
        tabs = r.context["mobile_tabs"]
        self.assertEqual([t["label"] for t in tabs], ["Home", "Tasks", "Attendance", "Requests"])

    def test_bottom_tabs_follow_the_role(self):
        self.login(self.founder)
        self.assertEqual(len(self.client.get("/").context["mobile_tabs"]), 4)

    def test_manifest_and_icons_exist(self):
        import json
        from pathlib import Path
        base = Path("static/pwa")
        m = json.loads((base / "manifest.json").read_text())
        self.assertEqual(m["display"], "standalone")
        for icon in m["icons"]:
            self.assertTrue((base / icon["src"].rsplit("/", 1)[1]).exists())

    def test_css_and_js_have_mobile_rules(self):
        css = open("static/css/app.css", encoding="utf-8").read()
        js = open("static/js/app.js", encoding="utf-8").read()
        for s in (".bottom-nav", "table.table-stack", "drawer-open"):
            self.assertIn(s, css)
        self.assertIn("e2eStackTables", js)

    def test_mobile_native_buttons_rules_exist(self):
        import re
        css = re.sub(r"\s+", "", open("static/css/app.css", encoding="utf-8").read())
        js = open("static/js/app.js", encoding="utf-8").read()
        for s in (".m-actionbar{", ".content .btn,", ".nav-tabs.nav-link{", "min-height:48px"):
            self.assertIn(re.sub(r"\s+", "", s), css)
        self.assertIn("m-actionbar", js)


class PurgeLeadsCommandTests(ERPTestCase):
    def test_dry_run_then_delete(self):
        from io import StringIO

        from django.core.management import call_command
        from leads.models import Lead, LeadActivity

        lead = Lead.objects.create(name="Purge Me", phone="9000000001")
        LeadActivity.objects.create(lead=lead, kind="NOTE", note="x") if hasattr(LeadActivity, "note") else None
        call_command("purge_leads", stdout=StringIO())
        self.assertEqual(Lead.objects.count(), 1)  # dry run changes nothing
        call_command("purge_leads", "--yes", stdout=StringIO())
        self.assertEqual(Lead.objects.count(), 0)


class LeadSheetPhoneTests(ERPTestCase):
    def test_float_and_scientific_numbers_keep_all_digits(self):
        from leads.services import _clean_phone

        for raw in (9876543210.0, "9876543210.0", "9.87654321E+9", 9876543210, "+91 98765 43210", "919876543210", "09876543210"):
            self.assertEqual(_clean_phone(raw), "9876543210", raw)