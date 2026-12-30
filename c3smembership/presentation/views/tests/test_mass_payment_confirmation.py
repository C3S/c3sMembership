# -*- coding: utf-8 -*-
"""
Tests for the mass payment confirmation and the invoice search.
"""

from datetime import date, datetime
from decimal import Decimal
import unittest

from pyramid import testing
from sqlalchemy import engine_from_config
import transaction

from c3smembership.data.model.base import (
    DBSession,
    Base,
)
from c3smembership.data.model.base.c3smember import C3sMember
from c3smembership.presentation.views.mass_payment_confirmation import (
    mass_payment_confirmation,
)
from c3smembership.presentation.views.toolbox import invoice_search_callback
from c3smembership.tests.integration_test_base import IntegrationTestCaseBase


HEADER = (
    '"Datum";"Gegenkonto Inhaber";"Verwendungszwecke";"Betrag";'
    '"Rechnungscode"\n')


def add_member_with_dues():
    """
    Add a member having the same invoice number in two years.
    """
    member = C3sMember(
        firstname='Ada',
        lastname='Lovelace',
        email='ada@example.com',
        address1='addr one',
        address2='addr two',
        postcode='12345',
        city='Footown',
        country='Foocountry',
        locale='de',
        date_of_birth=date(1980, 1, 2),
        email_is_confirmed=False,
        email_confirm_code='MASSPAYMENT',
        password='arandompassword',
        date_of_submission=date.today(),
        membership_type='normal',
        member_of_colsoc=False,
        name_of_colsoc='',
        num_shares=1,
    )
    DBSession().add(member)
    DBSession().flush()
    for year in (2025, 2026):
        dues = member.get_dues(year)
        dues.invoice_no = 7
        dues.set_amount(Decimal('50'))
    DBSession().flush()
    return member


class TestMassPaymentConfirmation(unittest.TestCase):
    """
    Tests the lookup of dues invoices and the confirmation of their payment.
    """

    def setUp(self):
        self.config = testing.setUp()
        self.config.add_route('detail', '/detail/{member_id}')
        self.config.add_route('error', '/error')
        engine = engine_from_config({'sqlalchemy.url': 'sqlite:///:memory:'})
        DBSession.configure(bind=engine)
        Base.metadata.create_all(engine)
        self.member = add_member_with_dues()

    def tearDown(self):
        transaction.abort()
        DBSession.remove()
        testing.tearDown()

    def _post(self, text):
        self.request = testing.DummyRequest(post={'text': text})
        return mass_payment_confirmation(self.request)

    def _confirm(self, invoice_code, name='Lovelace, Ada', amount='50,00'):
        row = f'"05.03.2026";"{name}";"dues";"{amount}";"{invoice_code}"\n'
        return self._post(HEADER + row)['outcome'][0]

    def _assert_not_confirmed(self, outcome, message):
        self.assertFalse(outcome['success'])
        self.assertIn(message, outcome['message'])
        self.assertFalse(self.member.get_dues(2026).paid)

    def _assert_rejected(self, text, message):
        response = self._post(text)

        self.assertIn('/error', response.location)
        self.assertIn(message, self.request.session.peek_flash('danger')[0])
        self.assertFalse(self.member.get_dues(2026).paid)

    def test_payment_is_confirmed(self):
        """
        The payment is recorded on the dues account of the invoice year only.
        """
        outcome = self._confirm('2026-0007')

        self.assertTrue(outcome['success'], outcome['message'])
        self.assertEqual(outcome['member_id'], self.member.id)
        dues = self.member.get_dues(2026)
        self.assertTrue(dues.paid)
        self.assertEqual(dues.balance, Decimal('0'))
        self.assertEqual(dues.paid_date, datetime(2026, 3, 5))
        self.assertFalse(self.member.get_dues(2025).paid)

    def test_already_paid(self):
        """
        A second payment for the same invoice is not recorded.
        """
        self._confirm('2026-0007')
        outcome = self._confirm('2026-0007')

        self.assertFalse(outcome['success'])
        self.assertIn('already paid', outcome['message'])
        self.assertEqual(
            self.member.get_dues(2026).amount_paid, Decimal('50'))

    def test_invoice_not_found(self):
        """
        An invoice number without a dues account of that year is reported.
        """
        outcome = self._confirm('2024-0007')

        self._assert_not_confirmed(outcome, 'not found')

    def test_wrong_amount(self):
        """
        Payments of other amounts than 50 € need manual confirmation.
        """
        outcome = self._confirm('2026-0007', amount='49,00')

        self._assert_not_confirmed(outcome, 'amounts and balances of 50')

    def test_wrong_balance(self):
        """
        Accounts with other balances than 50 € need manual confirmation.
        """
        self.member.get_dues(2026).set_reduced_amount(Decimal('25'))

        outcome = self._confirm('2026-0007')

        self._assert_not_confirmed(outcome, 'Dues in db is set to 25')

    def test_name_mismatch(self):
        """
        A payment from a different name needs manual confirmation.
        """
        outcome = self._confirm('2026-0007', name='Babbage, Charles')

        self._assert_not_confirmed(outcome, 'Name similarity')

    def test_malformed_invoice_number(self):
        """
        Invoice numbers not of the form 2345-6789 are reported.
        """
        outcome = self._confirm('dues2026-7')

        self._assert_not_confirmed(outcome, 'expected to match the form')

    def test_wrong_header(self):
        """
        A CSV with another header line is rejected.
        """
        self._assert_rejected(
            HEADER.replace('Betrag', 'Amount'), 'Expected CSV header line')

    def test_wrong_column_count(self):
        """
        A row with a missing column is rejected.
        """
        self._assert_rejected(
            HEADER + '"05.03.2026";"Lovelace, Ada";"50,00";"2026-0007"\n',
            'in line 2')

    def test_invoice_search(self):
        """
        The invoice search accepts both notations of the invoice code.
        """
        for code in ('2026-0007', 'C3S-dues2026-0007'):
            result = invoice_search_callback(
                testing.DummyRequest(), None, {'invoicecode': code})
            self.assertIn(f'/detail/{self.member.id}#dues', result.location)


class TestMassPaymentConfirmationWeb(IntegrationTestCaseBase):
    """
    Submits the form of the membership tools page through the whole app.
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        with transaction.manager:
            cls.member_id = add_member_with_dues().id

    def _submit(self, name):
        form = self.testapp.get('/membership-tools', status=200).forms[
            'mass_payment_confirmation_form']
        form['text'] = (
            HEADER + f'"05.03.2026";"{name}";"dues";"50,00";"2026-0007"\n')
        return form.submit('submit', status=200)

    def _get_dues(self):
        return C3sMember.get_by_id(self.member_id).get_dues(2026)

    def test_login_required(self):
        """
        Anonymous users must not confirm payments.
        """
        self.testapp.reset()
        self.testapp.post(
            '/mass_payment_confirmation', {'text': HEADER}, status=403)

    def test_submit_form(self):
        """
        A rejected payment links to the member, a matching one is persisted.
        """
        self.log_in()

        response = self._submit('Babbage, Charles')
        self.assertIn('Name similarity', response.text)
        link = response.click('Confirm manually')
        self.assertIn('Lovelace', link.text)
        self.assertFalse(self._get_dues().paid)

        response = self._submit('Lovelace, Ada')
        self.assertIn('Invoice number 2026-0007 confirmed', response.text)
        self.assertNotIn('Confirm manually', response.text)
        self.assertTrue(self._get_dues().paid)
