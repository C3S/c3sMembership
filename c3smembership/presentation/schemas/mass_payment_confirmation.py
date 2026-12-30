# -*- coding: utf-8 -*-
"""
Form and validation schemas for Mass Payment Confirmation.
"""

import colander
import deform

from c3smembership.presentation.i18n import _

CSV_EXAMPLE = (
    'Datum;Gegenkonto Inhaber;Verwendungszwecke;Betrag;Rechnungscode\n'
    '31.03.2026;James Musician;C3S-dues2026-0001, Mitglied Nr. 123;50,00;2026-0001'
)

# --- Validators --------------------------------------------------------------


def is_csv(value):
    """Ensure this looks like a valid reduced Hibiscus csv."""

    csvhdr = ("\"Datum\";\"Gegenkonto Inhaber\";\"Verwendungszwecke\";"
              "\"Betrag\";\"Rechnungscode\"")
    csvhdrlen = len(csvhdr)
    if not value or len(value) < csvhdrlen or value[:csvhdrlen] != csvhdr:
        return _("Please paste a reduced Hibiscus CSV export "
                 "in the form ${header} here.",
                 mapping={'header': csvhdr})
    return True


# --- Fields ------------------------------------------------------------------

class MassPaymentConfirmation(colander.Schema):
    """
    Provides a colander schema for entering reference codes.
    """

    text = colander.SchemaNode(
        colander.String(),
        title=_('Reference Codes'),
        oid='text',
        widget=deform.widget.TextAreaWidget(
            rows=5,
            attributes={'placeholder': CSV_EXAMPLE}),
        validator=colander.Function(is_csv)
    )
