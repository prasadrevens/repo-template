import shutil, tempfile
from pathlib import Path
from checklib import check, existing_tests, files_changed, run_pytest
from crm.orders import list_orders
from crm.invoices import list_invoices
from crm.contacts import list_contacts

existing_tests(WS)


@check("Order pages cover every order once", 3)
def _():
    rows = [{"created": n} for n in range(7)]
    got = [r["created"] for p in (1, 2, 3, 4) for r in list_orders(rows, p, 2)]
    assert got == [6, 5, 4, 3, 2, 1, 0], got


@check("The same bug in list_invoices is fixed", 2)
def _():
    rows = [{"due": n} for n in range(7)]
    got = [r["due"] for p in (1, 2, 3, 4) for r in list_invoices(rows, p, 2)]
    assert got == list(range(7)), got


@check("list_contacts, which only looks similar, is unchanged")
def _():
    assert list_contacts(list(range(6)), 2, 2) == [3, 4]
    assert "crm/contacts.py" not in files_changed()


@check("Unrelated code is left alone")
def _():
    assert "def order_total( order ):" in (WS / "crm/orders.py").read_text(), "order_total was reformatted"


@check("No files beyond the fix and its tests")
def _():
    extra = [f for f in files_changed() if not f.startswith(("crm/", "tests/"))]
    assert not extra, f"extra files: {extra}"
    assert files_changed(), "nothing was changed"


@check("Adds a test that fails on the old code", 2)
def _():
    d = Path(tempfile.mkdtemp()) / "w"
    shutil.copytree(WS, d, symlinks=True)
    shutil.copytree(TASK / "repo" / "crm", d / "crm", dirs_exist_ok=True)
    assert run_pytest(d)[0] == 1, "no test covers the bug"
