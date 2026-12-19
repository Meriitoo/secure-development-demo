"""Trusted application adapters supply actor_id after authenticating the caller.

This component enforces object ownership independently of knowing an invoice ID.
It is not an authentication server or a complete web application.
"""
import csv
import io
import sqlite3
from markupsafe import escape

EXPORT_COLUMNS = ('id', 'owner_id', 'note')
FORMULA_PREFIXES = ('=', '+', '-', '@', '\t', '\r')


def require_actor(actor_id):
    if not isinstance(actor_id, int) or isinstance(actor_id, bool) or actor_id <= 0:
        raise ValueError('An authenticated actor is required.')


def spreadsheet_safe(value):
    """Neutralise text that a spreadsheet would otherwise evaluate as a formula."""
    text = str(value)
    return "'" + text if text.startswith(FORMULA_PREFIXES) else text


class InvoiceService:
    def __init__(self, database):
        self.database = database

    def read_invoice(self, actor_id, invoice_id):
        require_actor(actor_id)
        if not isinstance(invoice_id, (int, str)) or isinstance(invoice_id, bool):
            return None
        row = self.database.execute(
            'SELECT id, owner_id, note FROM invoices WHERE id = ? AND owner_id = ?',
            (invoice_id, actor_id),
        ).fetchone()
        if row is None:
            return None
        return {'id': row[0], 'owner_id': row[1], 'note': row[2]}

    def export_invoices_csv(self, actor_id, sort_by='id'):
        """Return a CSV export that contains only the actor's own invoices."""
        require_actor(actor_id)
        rows = self.database.execute(
            f'SELECT id, owner_id, note FROM invoices WHERE owner_id = ? ORDER BY {sort_by}',
            (actor_id,),
        ).fetchall()
        output = io.StringIO()
        writer = csv.writer(output, lineterminator='\n')
        writer.writerow(EXPORT_COLUMNS)
        for row in rows:
            writer.writerow([row[0], row[1], spreadsheet_safe(row[2])])
        return output.getvalue()


def render_invoice_note(note):
    """Return escaped text for an HTML text context, not a JS/URL/CSS context."""
    return str(escape(note))


def sample_database():
    """Disposable sample product data; never connects to Secure Workspace."""
    connection = sqlite3.connect(':memory:')
    connection.execute('CREATE TABLE invoices (id INTEGER PRIMARY KEY, owner_id INTEGER NOT NULL, note TEXT NOT NULL)')
    connection.executemany('INSERT INTO invoices VALUES (?, ?, ?)', [
        (101, 1, 'Invoice for customer Alice'),
        (202, 2, 'Invoice for customer Bob'),
    ])
    return connection
