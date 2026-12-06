
import csv
import argparse
from pathlib import Path

COACH_ORDER = "ABCDEFGHJK"


def load_trains(trains_file):
    """Load train configurations and create empty seating layouts."""
    trains = {}

    with open(trains_file, "r", newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)

        for row in reader:
            train_id = row["train_id"]
            coach_count = int(row["coaches"])
            seats_per_coach = int(row["seats_per_coach"])

            trains[train_id] = {
                "seats_per_coach": seats_per_coach,
                "coaches": [
                    [None] * seats_per_coach
                    for _ in range(coach_count)
                ]
            }

    return trains


def load_events(events_file):
    """Read events, supporting files with or without a header."""
    events = []

    with open(events_file, "r", newline="", encoding="utf-8-sig") as file:
        reader = csv.reader(file)

        for row in reader:
            if not row:
                continue

            # Skip a header row if one exists.
            if row[0].strip().lower() == "seq":
                continue

            if len(row) < 5:
                raise ValueError(f"Invalid event row: {row}")

            events.append({
                "seq": int(row[0]),
                "train_id": row[1].strip(),
                "event": row[2].strip(),
                "party_id": row[3].strip(),
                "size": int(row[4]) if row[4].strip() else None
            })

    # Process events in sequence order.
    events.sort(key=lambda event: event["seq"])
    return events


def count_lonely_seats(coach, start, size):
    """
    Count empty seats directly beside the proposed block
    that would become lonely because their other side
    is a wall or an occupied seat.
    """
    lonely = 0
    seats_per_coach = len(coach)
    end = start + size - 1

    # Check the empty seat immediately to the left.
    left = start - 1

    if left >= 0 and coach[left] is None:
        other_left = left - 1

        if other_left < 0 or coach[other_left] is not None:
            lonely += 1

    # Check the empty seat immediately to the right.
    right = end + 1

    if right < seats_per_coach and coach[right] is None:
        other_right = right + 1

        if other_right >= seats_per_coach or coach[other_right] is not None:
            lonely += 1

    return lonely


def find_best_block(train, party_size):
    """
    Find the best available contiguous block.

    Ranking:
    1. Fewest lonely seats created.
    2. Earliest coach.
    3. Smallest distance from the coach centre.
    4. Leftmost block.
    """
    best_block = None
    best_rank = None

    seats_per_coach = train["seats_per_coach"]

    for coach_index, coach in enumerate(train["coaches"]):
        for start in range(seats_per_coach - party_size + 1):
            end = start + party_size

            # All seats in this block must be free.
            if any(coach[position] is not None
                   for position in range(start, end)):
                continue

            lonely = count_lonely_seats(coach, start, party_size)

            centre_distance = abs(
                2 * start + party_size - seats_per_coach
            )

            rank = (
                lonely,
                coach_index,
                centre_distance,
                start
            )

            if best_rank is None or rank < best_rank:
                best_rank = rank
                best_block = (coach_index, start)

    return best_block


def seat_party(party_id, seq, train, party):
    """Allocate a party to a block and record its first seat."""
    block = find_best_block(train, party["size"])

    if block is None:
        return False

    coach_index, start = block
    coach = train["coaches"][coach_index]

    for position in range(start, start + party["size"]):
        coach[position] = party_id

    coach_name = COACH_ORDER[coach_index]

    party["status"] = "SEATED"
    party["first_seat"] = f"{coach_name}{start + 1}"
    party["seated_at_seq"] = seq
    party["coach_index"] = coach_index
    party["start"] = start

    return True


def free_party_seats(party_id, train, party):
    """Free all seats belonging to a seated party."""
    coach_index = party["coach_index"]
    start = party["start"]
    size = party["size"]

    coach = train["coaches"][coach_index]

    for position in range(start, start + size):
        if coach[position] == party_id:
            coach[position] = None


def process_waiting_line(train_id, seq, trains, parties, waiting):
    """
    Scan the waiting line from oldest to newest.
    Seat every party that fits; retain parties that do not.
    """
    remaining = []

    for party_id in waiting[train_id]:
        party = parties[party_id]

        if not seat_party(
            party_id,
            seq,
            trains[train_id],
            party
        ):
            remaining.append(party_id)

    waiting[train_id] = remaining


def process_events(events, trains):
    parties = {}
    waiting = {train_id: [] for train_id in trains}

    # Keep output in the order parties first arrive.
    party_order = []

    for event in events:
        seq = event["seq"]
        train_id = event["train_id"]
        event_type = event["event"]
        party_id = event["party_id"]

        if train_id not in trains:
            raise ValueError(f"Unknown train: {train_id}")

        if event_type == "ARRIVE":
            if party_id in parties:
                raise ValueError(
                    f"Party arrived more than once: {party_id}"
                )

            party = {
                "train_id": train_id,
                "size": event["size"],
                "status": "WAITING",
                "first_seat": "",
                "seated_at_seq": "",
                "coach_index": None,
                "start": None
            }

            parties[party_id] = party
            party_order.append(party_id)

            if not seat_party(
                party_id,
                seq,
                trains[train_id],
                party
            ):
                waiting[train_id].append(party_id)

        elif event_type == "LEAVE":
            if party_id not in parties:
                raise ValueError(
                    f"Unknown party leaving: {party_id}"
                )

            party = parties[party_id]

            if party["train_id"] != train_id:
                raise ValueError(
                    f"Party {party_id} left the wrong train"
                )

            if party["status"] == "SEATED":
                free_party_seats(
                    party_id,
                    trains[train_id],
                    party
                )

                party["status"] = "LEFT"

                # Recheck the waiting line after freeing seats.
                process_waiting_line(
                    train_id,
                    seq,
                    trains,
                    parties,
                    waiting
                )

            elif party["status"] == "WAITING":
                waiting[train_id].remove(party_id)
                party["status"] = "LEFT"

            # A party that has already left needs no further action.

        else:
            raise ValueError(f"Unknown event type: {event_type}")

    results = []

    for party_id in party_order:
        party = parties[party_id]

        results.append({
            "party_id": party_id,
            "status": party["status"],
            "first_seat": party["first_seat"],
            "seated_at_seq": party["seated_at_seq"]
        })

    return results


def write_results(results, output_file):
    output_file = Path(output_file)
    output_file.parent.mkdir(parents=True, exist_ok=True)

    with open(output_file, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "party_id",
                "status",
                "first_seat",
                "seated_at_seq"
            ]
        )

        writer.writeheader()
        writer.writerows(results)


def run(data_dir, output_dir):
    data_dir = Path(data_dir)
    output_dir = Path(output_dir)

    trains = load_trains(data_dir / "trains.csv")
    events = load_events(data_dir / "counter_queue.csv")

    results = process_events(events, trains)

    output_file = output_dir / "part3_seating.csv"
    write_results(results, output_file)

    print("Part 3 completed successfully.")
    print(f"Events processed: {len(events)}")
    print(f"Parties processed: {len(results)}")
    print(f"Output: {output_file}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Last Seat - Part 3"
    )

    parser.add_argument("--data", required=True)
    parser.add_argument("--out", required=True)

    args = parser.parse_args()
    run(args.data, args.out)
