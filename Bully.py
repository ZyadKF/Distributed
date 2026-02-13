import threading
import queue
import time
from typing import Dict, List, Optional

class Message:
    def __init__(self, msg_type: str, sender_id: int, data=None):
        self.msg_type = msg_type      # "ELECTION", "OK", "COORDINATOR", "PING", "PONG"
        self.sender_id = sender_id
        self.data = data

class ProcessusBully(threading.Thread):
    def __init__(self, pid: int, all_ids: List[int], network: Dict[int, "ProcessusBully"]):
        super().__init__()
        self.pid = pid
        self.all_ids = all_ids
        self.network = network          # référence vers les autres processus
        self.alive = True
        self.coordinator: Optional[int] = None
        self.in_election = False

        self.inbox = queue.Queue()     # file de messages pour ce processus
        self.daemon = True             # le thread se termine avec le programme

    # Envoi de message à un autre processus
    def send(self, dest_id: int, msg: Message):
        dest = self.network.get(dest_id)
        if dest is not None and dest.alive:
            dest.inbox.put(msg)

    # Broadcast à tous les autres
    def broadcast(self, msg: Message):
        for pid in self.all_ids:
            if pid != self.pid:
                self.send(pid, msg)

    def run(self):
        # Boucle principale : traite les messages
        while True:
            try:
                msg: Message = self.inbox.get(timeout=1.0)
            except queue.Empty:
                continue
            if not self.alive:
                continue
            self.handle_message(msg)

    # ------------ Logique Bully ------------

    def start_election(self):
        if not self.alive:
            return
        if self.in_election:
            return
        print(f"[P{self.pid}] démarre une élection")
        self.in_election = True

        higher = [p for p in self.all_ids if p > self.pid]
        # Envoie ELECTION à tous les plus grands
        for h in higher:
            self.send(h, Message("ELECTION", self.pid))

        if not higher:
            # je suis déjà le plus grand
            self.become_coordinator()
            return

        # Attend des OK pendant un certain timeout
        got_ok = False
        timeout = time.time() + 2.0  # 2 secondes
        while time.time() < timeout:
            try:
                msg = self.inbox.get(timeout=0.2)
            except queue.Empty:
                continue
            if msg.msg_type == "OK":
                got_ok = True
                # Un plus grand est vivant, on va attendre COORDINATOR
            else:
                # Les autres messages sont re-traités
                self.handle_message(msg)

        if not got_ok:
            # Personne de plus grand n'a répondu, je deviens coord.
            self.become_coordinator()
        else:
            # Attendre qu'un coordinateur se déclare
            self.wait_for_coordinator()

    def wait_for_coordinator(self):
        timeout = time.time() + 4.0
        while time.time() < timeout:
            try:
                msg = self.inbox.get(timeout=0.5)
            except queue.Empty:
                continue
            if msg.msg_type == "COORDINATOR":
                self.handle_message(msg)
                return
            else:
                self.handle_message(msg)

        # Si on arrive ici, personne ne s'est déclaré coordinateur
        print(f"[P{self.pid}] timeout en attente de COORDINATOR, relance une élection")
        self.in_election = False
        self.start_election()

    def become_coordinator(self):
        print(f"[P{self.pid}] devient COORDINATOR")
        self.coordinator = self.pid
        self.in_election = False
        self.broadcast(Message("COORDINATOR", self.pid, data=self.pid))

    def handle_message(self, msg: Message):
        if msg.msg_type == "ELECTION":
            sender = msg.sender_id
            print(f"[P{self.pid}] reçoit ELECTION de P{sender}")
            if self.alive and sender < self.pid:
                # je suis plus grand : je réponds OK et je lance une élection
                self.send(sender, Message("OK", self.pid))
                if not self.in_election:
                    self.start_election()

        elif msg.msg_type == "OK":
            # "OK" est géré dans start_election / wait_for_coordinator
            # Ici on peut l'ignorer si reçu hors de ces phases
            print(f"[P{self.pid}] reçoit OK de P{msg.sender_id} (ignoré ou logué)")

        elif msg.msg_type == "COORDINATOR":
            new_coord = msg.data
            print(f"[P{self.pid}] apprend que P{new_coord} est COORDINATOR")
            self.coordinator = new_coord
            self.in_election = False

        elif msg.msg_type == "PING":
            # Pour illustrer un ping du coord à un autre
            self.send(msg.sender_id, Message("PONG", self.pid))

        elif msg.msg_type == "PONG":
            # pourrait servir à vérifier que le coord est vivant
            pass


def simulation_bully():
    # IDs des processus (par exemple 1..5)
    all_ids = [1, 2, 3, 4, 5]
    network: Dict[int, ProcessusBully] = {}

    # Création des processus
    for pid in all_ids:
        network[pid] = ProcessusBully(pid, all_ids, network)

    # Démarrage des threads
    for p in network.values():
        p.start()

    time.sleep(1)

    # On suppose que 5 est le coordinateur initial
    coord_id = 5
    for p in network.values():
        p.coordinator = coord_id
    print(f"Coordonnateur initial : P{coord_id}")

    # On « tue » le coordonnateur
    print("\n*** P5 crash ***\n")
    network[5].alive = False

    # Un processus détecte la panne et lance une élection
    time.sleep(1)
    network[2].start_election()

    # Laisser la simulation tourner un peu
    time.sleep(10)


if __name__ == "__main__":
    simulation_bully()
