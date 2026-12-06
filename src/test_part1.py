
import unittest

from src.part1 import validate_request, is_valid_seat


class TestPart1(unittest.TestCase):

    def setUp(self):
        self.trains = {
            "TN01": {
                "coaches": 4,
                "seats_per_coach": 8
            }
        }

    def make_request(self, **changes):
        request = {
            "request_id": "R001",
            "time_s": "10",
            "user_id": "U001",
            "action": "HOLD",
            "train_id": "TN01",
            "seats": "A1|A2",
            "ref_request_id": ""
        }
        request.update(changes)
        return request

    def test_valid_hold(self):
        self.assertEqual(
            validate_request(self.make_request(), self.trains),
            "OK"
        )

    def test_bad_action(self):
        self.assertEqual(
            validate_request(
                self.make_request(action="BOOK"), self.trains
            ),
            "BAD_ACTION"
        )

    def test_missing_user(self):
        self.assertEqual(
            validate_request(
                self.make_request(user_id=""), self.trains
            ),
            "MISSING_FIELD"
        )

    def test_missing_seats(self):
        self.assertEqual(
            validate_request(
                self.make_request(seats=""), self.trains
            ),
            "MISSING_FIELD"
        )

    def test_unknown_train(self):
        self.assertEqual(
            validate_request(
                self.make_request(train_id="TN99"), self.trains
            ),
            "UNKNOWN_TRAIN"
        )

    def test_too_many_seats(self):
        self.assertEqual(
            validate_request(
                self.make_request(
                    seats="A1|A2|A3|A4|A5|A6|A7"
                ),
                self.trains
            ),
            "BAD_QUANTITY"
        )

    def test_duplicate_seats(self):
        self.assertEqual(
            validate_request(
                self.make_request(seats="A1|A1"), self.trains
            ),
            "BAD_QUANTITY"
        )

    def test_invalid_seat(self):
        self.assertEqual(
            validate_request(
                self.make_request(seats="A9"), self.trains
            ),
            "BAD_SEAT"
        )

    def test_invalid_coach_i(self):
        self.assertEqual(
            validate_request(
                self.make_request(seats="I1"), self.trains
            ),
            "BAD_SEAT"
        )

    def test_coach_outside_train(self):
        self.assertEqual(
            validate_request(
                self.make_request(seats="E1"), self.trains
            ),
            "BAD_SEAT"
        )

    def test_empty_seat_token(self):
        self.assertEqual(
            validate_request(
                self.make_request(seats="A1||A2"), self.trains
            ),
            "BAD_SEAT"
        )

    def test_valid_seat_helper(self):
        self.assertTrue(
            is_valid_seat("C8", self.trains["TN01"])
        )

    def test_invalid_seat_helper(self):
        self.assertFalse(
            is_valid_seat("I1", self.trains["TN01"])
        )


if __name__ == "__main__":
    unittest.main()
