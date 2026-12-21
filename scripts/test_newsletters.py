"""Tests for the reader's mailing list attribution, offline."""
import unittest
from build_data import edit_mailing_list_leads


class LeadTests(unittest.TestCase):
    def test_header_never_becomes_a_lead(self):
        item = dict(id='sample', source='osssec', title='Re: Example',
                    why_en='Posted by Example Author on Dec 2 ======== raw material')
        feed = {'items': [item]}
        edit_mailing_list_leads(feed)
        self.assertEqual(item['byline'], 'Example Author')
        for field in ('why', 'why_en'):
            self.assertIn('Example Author', item[field])
            self.assertNotRegex(item[field], 'Posted by|====|raw material')
        before = item.copy()
        edit_mailing_list_leads(feed)
        self.assertEqual(item, before)

    def test_do_not_carry_email_or_change_editorial_leads(self):
        for contact in ('a@example.invalid', 'a at example dot invalid', 'a.example.invalid'):
            item = dict(id='other', source='fulldisclosure', title='Sample',
                        why='Posted by ' + contact + ' on Feb 12')
            edit_mailing_list_leads({'items': [item]})
            self.assertNotIn(contact, str(item))
        good = dict(id='third', source='osssec', title='Sample', why='A short update.')
        before = good.copy()
        edit_mailing_list_leads({'items': [good]})
        self.assertEqual(before, good)
