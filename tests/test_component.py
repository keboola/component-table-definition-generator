'''
Created on 12. 11. 2018

@author: esner
'''
import unittest
import mock
import os
from freezegun import freeze_time
from keboola.component.exceptions import UserException

from component import Component
from sapi_definition import Column, SapiTableDefinition


def _build_definition(destination_id) -> SapiTableDefinition:
    # `destination_id` is intentionally untyped: the input definition files are not schema-validated,
    # so anything JSON can express may reach the component here.
    return SapiTableDefinition(external_id='def_key',
                               name='some_table_def',
                               destination_id=destination_id,
                               columns=[Column(data_type='INT', order=1, name='id')])


class TestComponent(unittest.TestCase):

    # set global time to 2010-10-10 - affects functions like datetime.now()
    @freeze_time("2010-10-10")
    # set KBC_DATADIR env to non-existing dir
    @mock.patch.dict(os.environ, {'KBC_DATADIR': './non-existing-dir'})
    def test_run_no_cfg_fails(self):
        with self.assertRaises(ValueError):
            comp = Component()
            comp.run()


class TestGetTableDestination(unittest.TestCase):
    """
    `_get_table_destination` does not touch instance state, so the instance is built without running
    `__init__` to keep these tests hermetic (no data dir / no Storage client needed).
    """

    def setUp(self):
        self.component = Component.__new__(Component)

    def test_valid_destination_ids_are_resolved_unchanged(self):
        cases = [
            ('in.c-my-bucket', ('in.c-my-bucket', 'some_table_def')),
            ('in.c-my-bucket.my_table', ('in.c-my-bucket', 'my_table')),
            ('in.my-bucket', ('in.my-bucket', 'some_table_def')),
            ('out.c-my-bucket.my_table', ('out.c-my-bucket', 'my_table')),
        ]
        for destination_id, expected in cases:
            with self.subTest(destination_id=destination_id):
                result = self.component._get_table_destination(_build_definition(destination_id))
                self.assertEqual(expected, result)

    def test_destination_id_without_bucket_raises_user_exception(self):
        # Regression: `my-bucket` / `in` / `''` used to raise `IndexError: list index out of range` and a
        # missing or non-string value used to raise `AttributeError`. Both surfaced as an opaque internal
        # error (exit code 2) instead of a message the user can act on.
        for destination_id in ['my-bucket', 'in', '', None, 123]:
            with self.subTest(destination_id=destination_id):
                with self.assertRaises(UserException) as ctx:
                    self.component._get_table_destination(_build_definition(destination_id))
                self.assertIn('destination_id', str(ctx.exception))
                self.assertIn('stage.bucket', str(ctx.exception))
                # the message must name the definition key the user edits in the input file
                self.assertIn('def_key', str(ctx.exception))


if __name__ == "__main__":
    # import sys;sys.argv = ['', 'Test.testName']
    unittest.main()
