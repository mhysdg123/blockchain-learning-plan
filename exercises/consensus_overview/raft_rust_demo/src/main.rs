use std::collections::{HashMap, HashSet, VecDeque};

#[derive(Clone, Debug, PartialEq, Eq)]
enum Role {
    Follower,
    Candidate,
    Leader,
}

#[derive(Clone, Debug, PartialEq, Eq)]
struct LogEntry {
    term: u64,
    command: String,
}

#[derive(Clone, Debug)]
enum Message {
    RequestVote {
        term: u64,
        candidate_id: usize,
        last_log_index: usize,
        last_log_term: u64,
    },
    RequestVoteResponse {
        term: u64,
        vote_granted: bool,
    },
    AppendEntries {
        term: u64,
        leader_id: usize,
        prev_log_index: usize,
        prev_log_term: u64,
        entries: Vec<LogEntry>,
        leader_commit: usize,
    },
    AppendEntriesResponse {
        term: u64,
        success: bool,
        match_index: usize,
    },
}

#[derive(Clone, Debug)]
struct Envelope {
    from: usize,
    to: usize,
    message: Message,
}

struct RaftNode {
    id: usize,
    peers: Vec<usize>,
    role: Role,
    current_term: u64,
    voted_for: Option<usize>,
    leader_id: Option<usize>,
    log: Vec<LogEntry>,
    commit_index: usize,
    last_applied: usize,
    alive: bool,
    base_election_timeout: u64,
    election_timeout: u64,
    election_elapsed: u64,
    heartbeat_interval: u64,
    heartbeat_elapsed: u64,
    votes_received: HashSet<usize>,
    next_index: HashMap<usize, usize>,
    match_index: HashMap<usize, usize>,
}

impl RaftNode {
    fn new(id: usize, peers: Vec<usize>, election_timeout: u64, heartbeat_interval: u64) -> Self {
        Self {
            id,
            peers,
            role: Role::Follower,
            current_term: 0,
            voted_for: None,
            leader_id: None,
            log: Vec::new(),
            commit_index: 0,
            last_applied: 0,
            alive: true,
            base_election_timeout: election_timeout,
            election_timeout,
            election_elapsed: 0,
            heartbeat_interval,
            heartbeat_elapsed: 0,
            votes_received: HashSet::new(),
            next_index: HashMap::new(),
            match_index: HashMap::new(),
        }
    }

    fn last_log_index(&self) -> usize {
        self.log.len()
    }

    fn last_log_term(&self) -> u64 {
        self.log.last().map(|entry| entry.term).unwrap_or(0)
    }

    fn majority(&self) -> usize {
        (self.peers.len() + 1) / 2 + 1
    }

    fn reset_election_timer(&mut self) {
        self.election_elapsed = 0;
        self.election_timeout = self.base_election_timeout;
    }

    fn tick(&mut self, events: &mut Vec<String>) -> Vec<Envelope> {
        if !self.alive {
            return Vec::new();
        }

        if self.role == Role::Leader {
            self.heartbeat_elapsed += 1;
            if self.heartbeat_elapsed >= self.heartbeat_interval {
                self.heartbeat_elapsed = 0;
                events.push(format!(
                    "Node {} sends heartbeat for term {}.",
                    self.id, self.current_term
                ));
                return self.send_heartbeats();
            }
            return Vec::new();
        }

        self.election_elapsed += 1;
        if self.election_elapsed >= self.election_timeout {
            return self.start_election(events);
        }

        Vec::new()
    }

    fn start_election(&mut self, events: &mut Vec<String>) -> Vec<Envelope> {
        self.role = Role::Candidate;
        self.current_term += 1;
        self.voted_for = Some(self.id);
        self.votes_received.clear();
        self.votes_received.insert(self.id);
        self.leader_id = None;
        self.reset_election_timer();
        events.push(format!(
            "Node {} starts election for term {}.",
            self.id, self.current_term
        ));

        self.peers
            .iter()
            .map(|peer_id| Envelope {
                from: self.id,
                to: *peer_id,
                message: Message::RequestVote {
                    term: self.current_term,
                    candidate_id: self.id,
                    last_log_index: self.last_log_index(),
                    last_log_term: self.last_log_term(),
                },
            })
            .collect()
    }

    fn become_follower(&mut self, term: u64, leader_id: Option<usize>, events: &mut Vec<String>) {
        if self.role != Role::Follower || self.current_term != term || self.leader_id != leader_id {
            if let Some(leader) = leader_id {
                events.push(format!(
                    "Node {} becomes follower in term {} and recognizes leader {}.",
                    self.id, term, leader
                ));
            } else {
                events.push(format!("Node {} becomes follower in term {}.", self.id, term));
            }
        }

        self.role = Role::Follower;
        self.current_term = term;
        self.voted_for = None;
        self.leader_id = leader_id;
        self.votes_received.clear();
        self.heartbeat_elapsed = 0;
        self.reset_election_timer();
    }

    fn become_leader(&mut self, events: &mut Vec<String>) -> Vec<Envelope> {
        self.role = Role::Leader;
        self.leader_id = Some(self.id);
        self.heartbeat_elapsed = 0;
        self.next_index.clear();
        self.match_index.clear();

        for peer_id in &self.peers {
            self.next_index.insert(*peer_id, self.last_log_index() + 1);
            self.match_index.insert(*peer_id, 0);
        }
        self.match_index.insert(self.id, self.last_log_index());

        events.push(format!(
            "Node {} becomes leader for term {}.",
            self.id, self.current_term
        ));

        self.send_heartbeats()
    }

    fn send_heartbeats(&self) -> Vec<Envelope> {
        self.peers
            .iter()
            .map(|peer_id| self.build_append_entries(*peer_id))
            .collect()
    }

    fn build_append_entries(&self, peer_id: usize) -> Envelope {
        let default_next = self.last_log_index() + 1;
        let next_index = self.next_index.get(&peer_id).copied().unwrap_or(default_next);
        let prev_log_index = next_index.saturating_sub(1);
        let prev_log_term = if prev_log_index > 0 {
            self.log[prev_log_index - 1].term
        } else {
            0
        };
        let entries = self.log[(next_index - 1)..].to_vec();

        Envelope {
            from: self.id,
            to: peer_id,
            message: Message::AppendEntries {
                term: self.current_term,
                leader_id: self.id,
                prev_log_index,
                prev_log_term,
                entries,
                leader_commit: self.commit_index,
            },
        }
    }

    fn is_up_to_date(&self, last_log_index: usize, last_log_term: u64) -> bool {
        (last_log_term, last_log_index) >= (self.last_log_term(), self.last_log_index())
    }

    fn submit_command(&mut self, command: String, events: &mut Vec<String>) -> Vec<Envelope> {
        if !self.alive || self.role != Role::Leader {
            return Vec::new();
        }

        self.log.push(LogEntry {
            term: self.current_term,
            command: command.clone(),
        });
        self.match_index.insert(self.id, self.last_log_index());
        events.push(format!(
            "Leader {} appends command '{}' at index {}.",
            self.id,
            command,
            self.last_log_index()
        ));

        self.peers
            .iter()
            .map(|peer_id| self.build_append_entries(*peer_id))
            .collect()
    }

    fn handle_message(&mut self, envelope: Envelope, events: &mut Vec<String>) -> Vec<Envelope> {
        if !self.alive {
            return Vec::new();
        }

        let Envelope { from, to: _, message } = envelope;
        match message {
            Message::RequestVote {
                term,
                candidate_id,
                last_log_index,
                last_log_term,
            } => self.handle_request_vote(from, term, candidate_id, last_log_index, last_log_term, events),
            Message::RequestVoteResponse { term, vote_granted } => {
                self.handle_request_vote_response(from, term, vote_granted, events)
            }
            Message::AppendEntries {
                term,
                leader_id,
                prev_log_index,
                prev_log_term,
                entries,
                leader_commit,
            } => self.handle_append_entries(
                from,
                term,
                leader_id,
                prev_log_index,
                prev_log_term,
                entries,
                leader_commit,
                events,
            ),
            Message::AppendEntriesResponse {
                term,
                success,
                match_index,
            } => self.handle_append_entries_response(from, term, success, match_index, events),
        }
    }

    fn handle_request_vote(
        &mut self,
        sender: usize,
        term: u64,
        candidate_id: usize,
        last_log_index: usize,
        last_log_term: u64,
        events: &mut Vec<String>,
    ) -> Vec<Envelope> {
        if term < self.current_term {
            return vec![Envelope {
                from: self.id,
                to: sender,
                message: Message::RequestVoteResponse {
                    term: self.current_term,
                    vote_granted: false,
                },
            }];
        }

        if term > self.current_term {
            self.become_follower(term, None, events);
        }

        let mut vote_granted = false;
        if (self.voted_for.is_none() || self.voted_for == Some(candidate_id))
            && self.is_up_to_date(last_log_index, last_log_term)
        {
            self.voted_for = Some(candidate_id);
            self.reset_election_timer();
            vote_granted = true;
            events.push(format!(
                "Node {} votes for node {} in term {}.",
                self.id, candidate_id, term
            ));
        }

        vec![Envelope {
            from: self.id,
            to: sender,
            message: Message::RequestVoteResponse {
                term: self.current_term,
                vote_granted,
            },
        }]
    }

    fn handle_request_vote_response(
        &mut self,
        sender: usize,
        term: u64,
        vote_granted: bool,
        events: &mut Vec<String>,
    ) -> Vec<Envelope> {
        if term > self.current_term {
            self.become_follower(term, None, events);
            return Vec::new();
        }

        if self.role != Role::Candidate || term != self.current_term {
            return Vec::new();
        }

        if vote_granted {
            self.votes_received.insert(sender);
            events.push(format!(
                "Candidate {} receives vote from node {} ({}/{}).",
                self.id,
                sender,
                self.votes_received.len(),
                self.majority()
            ));
            if self.votes_received.len() >= self.majority() {
                return self.become_leader(events);
            }
        }

        Vec::new()
    }

    fn handle_append_entries(
        &mut self,
        sender: usize,
        term: u64,
        leader_id: usize,
        prev_log_index: usize,
        prev_log_term: u64,
        entries: Vec<LogEntry>,
        leader_commit: usize,
        events: &mut Vec<String>,
    ) -> Vec<Envelope> {
        if term < self.current_term {
            return vec![Envelope {
                from: self.id,
                to: sender,
                message: Message::AppendEntriesResponse {
                    term: self.current_term,
                    success: false,
                    match_index: self.last_log_index(),
                },
            }];
        }

        if term > self.current_term || self.role != Role::Follower || self.leader_id != Some(leader_id) {
            self.become_follower(term, Some(leader_id), events);
        } else {
            self.leader_id = Some(leader_id);
            self.reset_election_timer();
        }

        if prev_log_index > self.last_log_index() {
            return vec![Envelope {
                from: self.id,
                to: sender,
                message: Message::AppendEntriesResponse {
                    term: self.current_term,
                    success: false,
                    match_index: self.last_log_index(),
                },
            }];
        }

        if prev_log_index > 0 && self.log[prev_log_index - 1].term != prev_log_term {
            return vec![Envelope {
                from: self.id,
                to: sender,
                message: Message::AppendEntriesResponse {
                    term: self.current_term,
                    success: false,
                    match_index: prev_log_index - 1,
                },
            }];
        }

        let start_index = prev_log_index + 1;
        if !entries.is_empty() {
            self.merge_entries(start_index, &entries, events);
        }

        if leader_commit > self.commit_index {
            self.commit_index = usize::min(leader_commit, self.last_log_index());
            self.apply_committed_entries(events);
        }

        vec![Envelope {
            from: self.id,
            to: sender,
            message: Message::AppendEntriesResponse {
                term: self.current_term,
                success: true,
                match_index: self.last_log_index(),
            },
        }]
    }

    fn merge_entries(&mut self, start_index: usize, entries: &[LogEntry], events: &mut Vec<String>) {
        for (offset, entry) in entries.iter().enumerate() {
            let current_index = start_index + offset;
            if current_index <= self.last_log_index() && self.log[current_index - 1] != *entry {
                self.log.truncate(current_index - 1);
                break;
            }
        }

        let existing_len = self.last_log_index();
        for (offset, entry) in entries.iter().enumerate() {
            let current_index = start_index + offset;
            if current_index > existing_len {
                self.log.push(entry.clone());
                events.push(format!(
                    "Node {} appends replicated entry #{} ('{}', term {}).",
                    self.id, current_index, entry.command, entry.term
                ));
            }
        }
    }

    fn handle_append_entries_response(
        &mut self,
        sender: usize,
        term: u64,
        success: bool,
        match_index: usize,
        events: &mut Vec<String>,
    ) -> Vec<Envelope> {
        if term > self.current_term {
            self.become_follower(term, None, events);
            return Vec::new();
        }

        if self.role != Role::Leader || term != self.current_term {
            return Vec::new();
        }

        if !success {
            let default_next = self.last_log_index() + 1;
            let current_next = self.next_index.get(&sender).copied().unwrap_or(default_next);
            let backed_off = usize::max(1, usize::min(current_next.saturating_sub(1), match_index + 1));
            self.next_index.insert(sender, backed_off);
            events.push(format!(
                "Leader {} backs off next_index for node {} to {}.",
                self.id, sender, backed_off
            ));
            return vec![self.build_append_entries(sender)];
        }

        self.match_index.insert(sender, match_index);
        self.next_index.insert(sender, match_index + 1);

        let mut advanced = false;
        for index in (self.commit_index + 1)..=self.last_log_index() {
            let replicated = 1
                + self
                    .peers
                    .iter()
                    .filter(|peer_id| self.match_index.get(peer_id).copied().unwrap_or(0) >= index)
                    .count();
            if replicated >= self.majority() && self.log[index - 1].term == self.current_term {
                self.commit_index = index;
                advanced = true;
            }
        }

        if advanced {
            self.apply_committed_entries(events);
            events.push(format!(
                "Leader {} advances commit_index to {}.",
                self.id, self.commit_index
            ));
            return self.send_heartbeats();
        }

        Vec::new()
    }

    fn apply_committed_entries(&mut self, events: &mut Vec<String>) {
        while self.last_applied < self.commit_index {
            self.last_applied += 1;
            let entry = &self.log[self.last_applied - 1];
            events.push(format!(
                "Node {} applies entry #{} ('{}', term {}).",
                self.id, self.last_applied, entry.command, entry.term
            ));
        }
    }

    fn stop(&mut self, events: &mut Vec<String>) {
        self.alive = false;
        events.push(format!("Node {} is stopped.", self.id));
    }

    fn restart(&mut self, events: &mut Vec<String>) {
        self.alive = true;
        self.role = Role::Follower;
        self.voted_for = None;
        self.leader_id = None;
        self.votes_received.clear();
        self.heartbeat_elapsed = 0;
        self.reset_election_timer();
        events.push(format!(
            "Node {} is restarted as follower with term {}.",
            self.id, self.current_term
        ));
    }
}

struct RaftCluster {
    nodes: Vec<RaftNode>,
    queue: VecDeque<Envelope>,
    tick: u64,
}

impl RaftCluster {
    fn new() -> Self {
        Self {
            nodes: vec![
                RaftNode::new(1, vec![2, 3], 4, 2),
                RaftNode::new(2, vec![1, 3], 7, 2),
                RaftNode::new(3, vec![1, 2], 10, 2),
            ],
            queue: VecDeque::new(),
            tick: 0,
        }
    }

    fn node(&self, id: usize) -> &RaftNode {
        self.nodes.iter().find(|node| node.id == id).expect("node exists")
    }

    fn node_mut(&mut self, id: usize) -> &mut RaftNode {
        let index = self.nodes.iter().position(|node| node.id == id).expect("node exists");
        &mut self.nodes[index]
    }

    fn enqueue(&mut self, envelopes: Vec<Envelope>) {
        for envelope in envelopes {
            self.queue.push_back(envelope);
        }
    }

    fn flush_with_header(&self, header: &str, events: &[String]) {
        println!("\n=== {} ===", header);
        if events.is_empty() {
            println!("No visible cluster activity.");
            return;
        }

        for event in events {
            println!("{}", event);
        }
    }

    fn process_queue(&mut self, events: &mut Vec<String>) {
        while let Some(envelope) = self.queue.pop_front() {
            if !self.node(envelope.to).alive {
                events.push(format!(
                    "Message from node {} to node {} is dropped because node {} is down.",
                    envelope.from, envelope.to, envelope.to
                ));
                continue;
            }

            let outgoing = {
                let receiver = self.node_mut(envelope.to);
                receiver.handle_message(envelope, events)
            };
            self.enqueue(outgoing);
        }
    }

    fn step(&mut self) {
        self.tick += 1;
        let mut events = Vec::new();
        let node_ids: Vec<usize> = self.nodes.iter().map(|node| node.id).collect();

        for node_id in node_ids {
            let outgoing = {
                let node = self.node_mut(node_id);
                node.tick(&mut events)
            };
            self.enqueue(outgoing);
        }

        self.process_queue(&mut events);
        self.flush_with_header(&format!("tick {}", self.tick), &events);
    }

    fn run_ticks(&mut self, count: usize) {
        for _ in 0..count {
            self.step();
        }
    }

    fn current_leader(&self) -> Option<usize> {
        self.nodes
            .iter()
            .find(|node| node.alive && node.role == Role::Leader)
            .map(|node| node.id)
    }

    fn submit(&mut self, command: &str) {
        let mut events = Vec::new();
        let Some(leader_id) = self.current_leader() else {
            events.push(format!(
                "Client command '{}' cannot be submitted because there is no leader.",
                command
            ));
            self.flush_with_header(&format!("client submit @ tick {}", self.tick), &events);
            return;
        };

        let outgoing = {
            let leader = self.node_mut(leader_id);
            leader.submit_command(command.to_string(), &mut events)
        };
        self.enqueue(outgoing);
        self.process_queue(&mut events);
        self.flush_with_header(&format!("client submit @ tick {}", self.tick), &events);
    }

    fn stop_node(&mut self, node_id: usize) {
        let mut events = Vec::new();
        self.node_mut(node_id).stop(&mut events);
        self.flush_with_header(&format!("fault injection @ tick {}", self.tick), &events);
    }

    fn restart_node(&mut self, node_id: usize) {
        let mut events = Vec::new();
        self.node_mut(node_id).restart(&mut events);
        self.flush_with_header(&format!("recovery @ tick {}", self.tick), &events);
    }

    fn committed_prefix_consistent(&self) -> bool {
        let prefixes: Vec<Vec<String>> = self
            .nodes
            .iter()
            .map(|node| {
                node.log
                    .iter()
                    .take(node.commit_index)
                    .map(|entry| entry.command.clone())
                    .collect::<Vec<_>>()
            })
            .collect();

        prefixes.windows(2).all(|window| window[0] == window[1])
    }

    fn print_summary(&self) {
        println!("\n=== final cluster summary ===");
        for node in &self.nodes {
            let log_summary: Vec<String> = node
                .log
                .iter()
                .enumerate()
                .map(|(index, entry)| format!("{}:{}@t{}", index + 1, entry.command, entry.term))
                .collect();
            let role = match node.role {
                Role::Follower => "Follower",
                Role::Candidate => "Candidate",
                Role::Leader => "Leader",
            };
            println!(
                "Node {} | role={:<9} | alive={:<5} | term={} | commit_index={} | log={:?}",
                node.id, role, node.alive, node.current_term, node.commit_index, log_summary
            );
        }
        println!(
            "Committed prefix consistent: {}",
            self.committed_prefix_consistent()
        );
    }
}

fn main() {
    let mut cluster = RaftCluster::new();

    println!("Raft single-process demo: 3 nodes, leader election, log replication, leader failover.");

    cluster.run_ticks(5);
    cluster.submit("set x = 1");
    cluster.run_ticks(2);
    cluster.submit("set y = 2");
    cluster.run_ticks(2);

    let original_leader = cluster
        .current_leader()
        .expect("expected a leader before failover demo");

    cluster.stop_node(original_leader);
    cluster.run_ticks(8);
    cluster.submit("set z = 3");
    cluster.run_ticks(2);

    cluster.restart_node(original_leader);
    cluster.run_ticks(4);
    cluster.print_summary();
}
