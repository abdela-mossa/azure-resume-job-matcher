"""SQL-013 refusal contracts with the real, unpatched support boundary.

Other isolated unit tests patch the boundary only within individual methods to
exercise retained algorithms using fake adapters. They do not prove support is
enabled, that SQL is compatible, or that any Azure workflow succeeds.
"""
import unittest
from unittest.mock import Mock

from emerald.errors import Unavailable
from emerald.repository import SqlRepository
from emerald.schema_compat import require_support_schema
from emerald.service import Backend


class SupportReleaseBoundaryTests(unittest.TestCase):
    def test_real_release_boundary_refuses_support(self):
        with self.assertRaisesRegex(Unavailable, 'approved database release'):
            require_support_schema()

    def test_repository_refuses_before_opening_sql(self):
        connect = Mock(side_effect=AssertionError('SQL must not be opened'))
        repo = SqlRepository(connect)
        for operation in (
            lambda: repo.support_receipt('owner', 'key', {}, []),
            lambda: repo.begin_board_create('outbox', 'lease', 'request'),
            lambda: repo.staff_case('request'),
        ):
            with self.subTest(operation=operation):
                with self.assertRaisesRegex(Unavailable, 'approved database release'):
                    operation()
                connect.assert_not_called()

    def test_worker_refuses_before_any_dependency_or_side_effect(self):
        backend = Backend.__new__(Backend)
        backend.require_worker = Mock()
        backend.require_component = Mock()
        backend.repo = Mock()
        backend.blobs = Mock()
        backend.boards = Mock()
        backend.queue = Mock()
        item = dict(id='outbox', lease_token='lease', aggregate_id='request',
                    payload='{}', kind='support', attempt=1)
        with self.assertRaisesRegex(Unavailable, 'approved database release'):
            backend.transfer(item)
        backend.require_worker.assert_not_called()
        backend.require_component.assert_not_called()
        for dependency in (backend.repo, backend.blobs, backend.boards, backend.queue):
            self.assertEqual(dependency.mock_calls, [])
