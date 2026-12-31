# -*- coding: utf-8 -*-
"""
Test the post_processing module
"""

from unittest import TestCase, mock

from c3smembership.presentation.view_processing.post_processing import (
    MultiPostProcessor,
)


class TestMultiPostProcessor(TestCase):
    """
    Test the MultiPostProcessor class
    """

    def test(self):
        """
        Test the __init__ and __call__ methods

        1. Processors without result
        2. Processors with result
        """
        # 1. Processors without result
        proc1 = mock.Mock()
        proc1.side_effect = [None]
        proc2 = mock.Mock()
        proc2.side_effect = [None]
        processor = MultiPostProcessor([proc1, proc2])
        result = processor('response', 'context', 'request')
        self.assertIsNone(result)

        # 2. Processors with result
        proc1 = mock.Mock()
        proc1.side_effect = ['proc1 result']
        proc2 = mock.Mock()
        proc2.side_effect = [None]
        processor = MultiPostProcessor([proc1, proc2])
        result = processor('response', 'context', 'request')
        self.assertEqual(result, 'proc1 result')
