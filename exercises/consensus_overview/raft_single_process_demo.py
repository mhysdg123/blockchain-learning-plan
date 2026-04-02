from __future__ import annotations

from collections import deque
from dataclasses import dataclass


FOLLOWER = "Follower"
CANDIDATE = "Candidate"
LEADER = "Leader"


@dataclass(frozen=True)
class LogEntry:
    term: int
    command: str


@dataclass(frozen=True)
class RequestVote:
    term: int
    candidate_id: int
    last_log_index: int
    last_log_term: int


@dataclass(frozen=True)
class RequestVoteResponse:
    term: int
    vote_granted: bool


@dataclass(frozen=True)
class AppendEntries:
    term: int
    leader_id: int
    prev_log_index: int
    prev_log_term: int
    entries: list[LogEntry]
    leader_commit: int


@dataclass(frozen=True)
class AppendEntriesResponse:
    term: int
    success: bool
    match_index: int


Message = RequestVote | RequestVoteResponse | AppendEntries | AppendEntriesResponse


@dataclass(frozen=True)
class Envelope:
    sender: int
    receiver: int
    message: Message


class RaftNode:
    def __init__(self, node_id: int, peer_ids: list[int], election_timeout: int, heartbeat_interval: int = 2) -> None:
        self.id = node_id
        self.peer_ids = peer_ids
        self.role = FOLLOWER
        self.current_term = 0
        self.voted_for: int | None = None
        self.leader_id: int | None = None
        self.log: list[LogEntry] = []
        self.commit_index = 0
        self.last_applied = 0
        self.alive = True

        self.base_election_timeout = election_timeout
        self.election_timeout = election_timeout
        self.election_elapsed = 0
        self.heartbeat_interval = heartbeat_interval
        self.heartbeat_elapsed = 0

        self.votes_received: set[int] = set()
        self.next_index: dict[int, int] = {}
        self.match_index: dict[int, int] = {}

    @property
    def last_log_index(self) -> int:
        return len(self.log)

    @property
    def last_log_term(self) -> int:
        return self.log[-1].term if self.log else 0

    @property
    def majority(self) -> int:
        return (len(self.peer_ids) + 1) // 2 + 1

    def reset_election_timer(self) -> None:
        self.election_elapsed = 0
        self.election_timeout = self.base_election_timeout

    def tick(self, events: list[str]) -> list[Envelope]:
        if not self.alive:
            return []

        if self.role == LEADER:
            self.heartbeat_elapsed += 1
            if self.heartbeat_elapsed >= self.heartbeat_interval:
                self.heartbeat_elapsed = 0
                events.append(f"Node {self.id} sends heartbeat for term {self.current_term}.")
                return self.send_heartbeats()
            return []

        self.election_elapsed += 1
        if self.election_elapsed >= self.election_timeout:
            return self.start_election(events)
        return []

    def start_election(self, events: list[str]) -> list[Envelope]:
        self.role = CANDIDATE
        self.current_term += 1
        self.voted_for = self.id
        self.votes_received = {self.id}
        self.leader_id = None
        self.reset_election_timer()
        events.append(f"Node {self.id} starts election for term {self.current_term}.")
        return [
            Envelope(
                sender=self.id,
                receiver=peer_id,
                message=RequestVote(
                    term=self.current_term,
                    candidate_id=self.id,
                    last_log_index=self.last_log_index,
                    last_log_term=self.last_log_term,
                ),
            )
            for peer_id in self.peer_ids
        ]

    def become_follower(self, term: int, events: list[str], leader_id: int | None = None) -> None:
        if self.role != FOLLOWER or term != self.current_term or leader_id != self.leader_id:
            events.append(
                f"Node {self.id} becomes follower in term {term}"
                + (f" and recognizes leader {leader_id}." if leader_id is not None else ".")
            )
        self.role = FOLLOWER
        self.current_term = term
        self.voted_for = None
        self.votes_received.clear()
        self.leader_id = leader_id
        self.heartbeat_elapsed = 0
        self.reset_election_timer()

    def become_leader(self, events: list[str]) -> list[Envelope]:
        self.role = LEADER
        self.leader_id = self.id
        self.heartbeat_elapsed = 0
        self.next_index = {peer_id: self.last_log_index + 1 for peer_id in self.peer_ids}
        self.match_index = {peer_id: 0 for peer_id in self.peer_ids}
        self.match_index[self.id] = self.last_log_index
        events.append(f"Node {self.id} becomes leader for term {self.current_term}.")
        return self.send_heartbeats()

    def send_heartbeats(self) -> list[Envelope]:
        return [self.build_append_entries(peer_id) for peer_id in self.peer_ids]

    def build_append_entries(self, peer_id: int) -> Envelope:
        next_index = self.next_index.get(peer_id, self.last_log_index + 1)
        prev_log_index = next_index - 1
        prev_log_term = self.log[prev_log_index - 1].term if prev_log_index > 0 else 0
        entries = self.log[next_index - 1 :]
        return Envelope(
            sender=self.id,
            receiver=peer_id,
            message=AppendEntries(
                term=self.current_term,
                leader_id=self.id,
                prev_log_index=prev_log_index,
                prev_log_term=prev_log_term,
                entries=entries,
                leader_commit=self.commit_index,
            ),
        )

    def is_up_to_date(self, last_log_index: int, last_log_term: int) -> bool:
        return (last_log_term, last_log_index) >= (self.last_log_term, self.last_log_index)

    def submit_command(self, command: str, events: list[str]) -> list[Envelope]:
        if self.role != LEADER or not self.alive:
            return []

        self.log.append(LogEntry(term=self.current_term, command=command))
        self.match_index[self.id] = self.last_log_index
        events.append(f"Leader {self.id} appends command '{command}' at index {self.last_log_index}.")
        return [self.build_append_entries(peer_id) for peer_id in self.peer_ids]

    def handle_message(self, envelope: Envelope, events: list[str]) -> list[Envelope]:
        if not self.alive:
            return []

        message = envelope.message
        if isinstance(message, RequestVote):
            return self.handle_request_vote(envelope.sender, message, events)
        if isinstance(message, RequestVoteResponse):
            return self.handle_request_vote_response(envelope.sender, message, events)
        if isinstance(message, AppendEntries):
            return self.handle_append_entries(envelope.sender, message, events)
        return self.handle_append_entries_response(envelope.sender, message, events)

    def handle_request_vote(self, sender: int, message: RequestVote, events: list[str]) -> list[Envelope]:
        if message.term < self.current_term:
            return [
                Envelope(
                    sender=self.id,
                    receiver=sender,
                    message=RequestVoteResponse(term=self.current_term, vote_granted=False),
                )
            ]

        if message.term > self.current_term:
            self.become_follower(message.term, events)

        vote_granted = False
        if (self.voted_for is None or self.voted_for == message.candidate_id) and self.is_up_to_date(
            message.last_log_index, message.last_log_term
        ):
            self.voted_for = message.candidate_id
            vote_granted = True
            self.reset_election_timer()
            events.append(f"Node {self.id} votes for node {message.candidate_id} in term {message.term}.")

        return [
            Envelope(
                sender=self.id,
                receiver=sender,
                message=RequestVoteResponse(term=self.current_term, vote_granted=vote_granted),
            )
        ]

    def handle_request_vote_response(
        self, sender: int, message: RequestVoteResponse, events: list[str]
    ) -> list[Envelope]:
        if message.term > self.current_term:
            self.become_follower(message.term, events)
            return []

        if self.role != CANDIDATE or message.term != self.current_term:
            return []

        if message.vote_granted:
            self.votes_received.add(sender)
            events.append(
                f"Candidate {self.id} receives vote from node {sender} "
                f"({len(self.votes_received)}/{self.majority})."
            )
            if len(self.votes_received) >= self.majority:
                return self.become_leader(events)

        return []

    def handle_append_entries(self, sender: int, message: AppendEntries, events: list[str]) -> list[Envelope]:
        if message.term < self.current_term:
            return [
                Envelope(
                    sender=self.id,
                    receiver=sender,
                    message=AppendEntriesResponse(term=self.current_term, success=False, match_index=self.last_log_index),
                )
            ]

        if message.term > self.current_term or self.role != FOLLOWER or self.leader_id != sender:
            self.become_follower(message.term, events, leader_id=sender)
        else:
            self.leader_id = sender
            self.reset_election_timer()

        if message.prev_log_index > self.last_log_index:
            return [
                Envelope(
                    sender=self.id,
                    receiver=sender,
                    message=AppendEntriesResponse(term=self.current_term, success=False, match_index=self.last_log_index),
                )
            ]

        if message.prev_log_index > 0:
            local_prev_term = self.log[message.prev_log_index - 1].term
            if local_prev_term != message.prev_log_term:
                return [
                    Envelope(
                        sender=self.id,
                        receiver=sender,
                        message=AppendEntriesResponse(
                            term=self.current_term,
                            success=False,
                            match_index=message.prev_log_index - 1,
                        ),
                    )
                ]

        start_index = message.prev_log_index + 1
        if message.entries:
            self.merge_entries(start_index, message.entries, events)

        if message.leader_commit > self.commit_index:
            self.commit_index = min(message.leader_commit, self.last_log_index)
            self.apply_committed_entries(events)

        return [
            Envelope(
                sender=self.id,
                receiver=sender,
                message=AppendEntriesResponse(term=self.current_term, success=True, match_index=self.last_log_index),
            )
        ]

    def merge_entries(self, start_index: int, entries: list[LogEntry], events: list[str]) -> None:
        for offset, entry in enumerate(entries):
            current_index = start_index + offset
            if current_index <= self.last_log_index:
                local_entry = self.log[current_index - 1]
                if local_entry != entry:
                    del self.log[current_index - 1 :]
                    break

        existing_len = self.last_log_index
        for offset, entry in enumerate(entries):
            current_index = start_index + offset
            if current_index > existing_len:
                self.log.append(entry)
                events.append(
                    f"Node {self.id} appends replicated entry #{current_index} "
                    f"('{entry.command}', term {entry.term})."
                )

    def handle_append_entries_response(
        self, sender: int, message: AppendEntriesResponse, events: list[str]
    ) -> list[Envelope]:
        if message.term > self.current_term:
            self.become_follower(message.term, events)
            return []

        if self.role != LEADER or message.term != self.current_term:
            return []

        if not message.success:
            current_next = self.next_index.get(sender, self.last_log_index + 1)
            self.next_index[sender] = max(1, min(current_next - 1, message.match_index + 1))
            events.append(
                f"Leader {self.id} backs off next_index for node {sender} to {self.next_index[sender]}."
            )
            return [self.build_append_entries(sender)]

        self.match_index[sender] = message.match_index
        self.next_index[sender] = message.match_index + 1

        advanced = False
        for index in range(self.commit_index + 1, self.last_log_index + 1):
            replicated = 1 + sum(1 for peer_id in self.peer_ids if self.match_index.get(peer_id, 0) >= index)
            if replicated >= self.majority and self.log[index - 1].term == self.current_term:
                self.commit_index = index
                advanced = True

        if advanced:
            self.apply_committed_entries(events)
            events.append(f"Leader {self.id} advances commit_index to {self.commit_index}.")
            return self.send_heartbeats()

        return []

    def apply_committed_entries(self, events: list[str]) -> None:
        while self.last_applied < self.commit_index:
            self.last_applied += 1
            entry = self.log[self.last_applied - 1]
            events.append(
                f"Node {self.id} applies entry #{self.last_applied} "
                f"('{entry.command}', term {entry.term})."
            )

    def stop(self, events: list[str]) -> None:
        self.alive = False
        events.append(f"Node {self.id} is stopped.")

    def restart(self, events: list[str]) -> None:
        self.alive = True
        self.role = FOLLOWER
        self.voted_for = None
        self.leader_id = None
        self.votes_received.clear()
        self.heartbeat_elapsed = 0
        self.reset_election_timer()
        events.append(f"Node {self.id} is restarted as follower with term {self.current_term}.")


class RaftCluster:
    def __init__(self) -> None:
        self.nodes = {
            1: RaftNode(node_id=1, peer_ids=[2, 3], election_timeout=4),
            2: RaftNode(node_id=2, peer_ids=[1, 3], election_timeout=7),
            3: RaftNode(node_id=3, peer_ids=[1, 2], election_timeout=10),
        }
        self.queue: deque[Envelope] = deque()
        self.tick_count = 0
        self.history: list[str] = []

    def enqueue(self, envelopes: list[Envelope]) -> None:
        self.queue.extend(envelopes)

    def flush_events(self, header: str, events: list[str]) -> None:
        print(f"\n=== {header} ===")
        if not events:
            print("No visible cluster activity.")
            self.history.append(f"[{header}] No visible cluster activity.")
            return

        for event in events:
            print(event)
            self.history.append(f"[{header}] {event}")

    def process_queue(self, events: list[str]) -> None:
        while self.queue:
            envelope = self.queue.popleft()
            receiver = self.nodes[envelope.receiver]
            if not receiver.alive:
                events.append(
                    f"Message from node {envelope.sender} to node {envelope.receiver} is dropped "
                    f"because node {envelope.receiver} is down."
                )
                continue

            outgoing = receiver.handle_message(envelope, events)
            self.enqueue(outgoing)

    def step(self) -> None:
        self.tick_count += 1
        events: list[str] = []

        for node_id in sorted(self.nodes):
            outgoing = self.nodes[node_id].tick(events)
            self.enqueue(outgoing)

        self.process_queue(events)
        self.flush_events(f"tick {self.tick_count}", events)

    def run_ticks(self, count: int) -> None:
        for _ in range(count):
            self.step()

    def current_leader(self) -> int | None:
        for node in self.nodes.values():
            if node.alive and node.role == LEADER:
                return node.id
        return None

    def submit(self, command: str) -> None:
        events: list[str] = []
        leader_id = self.current_leader()
        if leader_id is None:
            events.append(f"Client command '{command}' cannot be submitted because there is no leader.")
            self.flush_events(f"client submit @ tick {self.tick_count}", events)
            return

        outgoing = self.nodes[leader_id].submit_command(command, events)
        self.enqueue(outgoing)
        self.process_queue(events)
        self.flush_events(f"client submit @ tick {self.tick_count}", events)

    def stop_node(self, node_id: int) -> None:
        events: list[str] = []
        self.nodes[node_id].stop(events)
        self.flush_events(f"fault injection @ tick {self.tick_count}", events)

    def restart_node(self, node_id: int) -> None:
        events: list[str] = []
        self.nodes[node_id].restart(events)
        self.flush_events(f"recovery @ tick {self.tick_count}", events)

    def committed_prefix_consistent(self) -> bool:
        committed_prefixes = []
        for node in self.nodes.values():
            prefix = [entry.command for entry in node.log[: node.commit_index]]
            committed_prefixes.append(prefix)
        return len({tuple(prefix) for prefix in committed_prefixes}) == 1

    def print_summary(self) -> None:
        print("\n=== final cluster summary ===")
        for node_id in sorted(self.nodes):
            node = self.nodes[node_id]
            log_summary = [f"{index}:{entry.command}@t{entry.term}" for index, entry in enumerate(node.log, start=1)]
            print(
                f"Node {node.id} | role={node.role:<9} | alive={node.alive!s:<5} | "
                f"term={node.current_term} | commit_index={node.commit_index} | log={log_summary}"
            )
        print(f"Committed prefix consistent: {self.committed_prefix_consistent()}")


def run_demo() -> None:
    cluster = RaftCluster()

    print("Raft single-process demo: 3 nodes, leader election, log replication, leader failover.\n")

    cluster.run_ticks(5)
    cluster.submit("set x = 1")
    cluster.run_ticks(2)
    cluster.submit("set y = 2")
    cluster.run_ticks(2)

    original_leader = cluster.current_leader()
    if original_leader is None:
        raise RuntimeError("Expected a leader before failover demo.")

    cluster.stop_node(original_leader)
    cluster.run_ticks(8)
    cluster.submit("set z = 3")
    cluster.run_ticks(2)

    cluster.restart_node(original_leader)
    cluster.run_ticks(4)
    cluster.print_summary()


if __name__ == "__main__":
    run_demo()
