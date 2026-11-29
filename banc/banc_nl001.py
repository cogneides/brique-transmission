"""
Suite de tests unitaires pour un simulateur fictif de réservation de salle.
Note : Tests proposés pour exécution locale par le demandeur (aucune exécution réalisée par le délégué).
v2 (revue Claude, 29/11/2026) : le cas concurrent force l'entrelacement par un point d'injection ;
un mutant sans verrou doit le faire échouer. Accusés vérifiés dans les cas nominal et occupé.
"""

import threading
import unittest


class SimulatedRoomService:

  def __init__(self):
    self.lock = threading.Lock()
    self.is_occupied = False
    self.current_booking = None
    self.events = []  # Journal d'audit / traces métier en mémoire
    self.receipts = []  # Accusés de confirmation délivrés
    self.after_check = None  # Point d'injection de test, entre le contrôle d'occupation et la prise

  def reserve(
      self,
      client_id,
      has_mandate=False,
      has_permission=False,
      simulate_crash=False,
  ):
    # Matrice mandat / permission : refus par défaut, actif si et seulement si les deux sont présents
    if not (has_mandate and has_permission):
      return False, "DENIED_UNAUTHORIZED"

    with self.lock:
      if self.is_occupied:
        # Refus si occupé, sans altération du journal métier
        return False, "DENIED_OCCUPIED"
      if self.after_check:
        self.after_check()

      # Enregistrement de l'événement de préparation
      self.events.append(f"PREPARE:{client_id}")

      # Simulation de panne après enregistrement de préparation (aucun accusé ni validation)
      if simulate_crash:
        raise RuntimeError("SIMULATED_FAILURE_AFTER_PREPARE")

      self.is_occupied = True
      self.current_booking = client_id
      self.events.append(f"ADMITTED:{client_id}")
      self.receipts.append(f"RECEIPT:{client_id}")
      return True, f"SUCCESS:{client_id}"

  def release(self, client_id):
    with self.lock:
      if self.is_occupied and self.current_booking == client_id:
        self.is_occupied = False
        self.current_booking = None
        self.events.append(f"RELEASED:{client_id}")
        return True
      return False


class TestSimulatedRoomService(unittest.TestCase):

  def setUp(self):
    self.service = SimulatedRoomService()

  def test_nominal_flow_release_and_rebooking(self):
    # 1. Admission nominale
    ok, _ = self.service.reserve(
        "client_A", has_mandate=True, has_permission=True
    )
    self.assertTrue(ok)
    self.assertIn("RECEIPT:client_A", self.service.receipts)
    self.assertTrue(self.service.is_occupied)

    # 2. Libération
    released = self.service.release("client_A")
    self.assertTrue(released)
    self.assertFalse(self.service.is_occupied)

    # 3. Ré-admission subséquente
    ok2, _ = self.service.reserve(
        "client_B", has_mandate=True, has_permission=True
    )
    self.assertTrue(ok2)
    self.assertEqual(self.service.current_booking, "client_B")
    self.assertEqual(self.service.receipts, ["RECEIPT:client_A", "RECEIPT:client_B"])
    self.assertEqual(
        self.service.events,
        [
            "PREPARE:client_A",
            "ADMITTED:client_A",
            "RELEASED:client_A",
            "PREPARE:client_B",
            "ADMITTED:client_B",
        ],
    )

  def test_occupied_rejection_leaves_journal_untouched(self):
    self.service.reserve("client_A", has_mandate=True, has_permission=True)
    journal_snapshot = list(self.service.events)
    receipts_snapshot = list(self.service.receipts)

    ok, reason = self.service.reserve(
        "client_B", has_mandate=True, has_permission=True
    )
    self.assertFalse(ok)
    self.assertEqual(reason, "DENIED_OCCUPIED")
    # Le journal métier et les accusés ne doivent pas être modifiés lors d'un refus d'occupation
    self.assertEqual(self.service.events, journal_snapshot)
    self.assertEqual(self.service.receipts, receipts_snapshot)
    self.assertEqual(self.service.current_booking, "client_A")

  def test_concurrent_admissions_with_barrier(self):
    barrier = threading.Barrier(2)
    results = []
    res_lock = threading.Lock()
    # Entrelacement forcé : le premier émetteur qui a passé le contrôle attend que le second
    # l'ait passé aussi. Avec exclusion mutuelle, le second ne l'atteint jamais et l'attente
    # expire ; sans exclusion, les deux passent et le test échoue (mutant sans verrou).
    passed = []
    both_passed = threading.Event()

    def after_check():
      with res_lock:
        passed.append(threading.current_thread().name)
        if len(passed) == 2:
          both_passed.set()
      both_passed.wait(timeout=0.5)

    self.service.after_check = after_check

    def worker(client_id):
      try:
        barrier.wait(timeout=2.0)
        res = self.service.reserve(
            client_id, has_mandate=True, has_permission=True
        )
        with res_lock:
          results.append(res)
      except Exception as exc:
        with res_lock:
          results.append((False, str(exc)))

    t1 = threading.Thread(target=worker, args=("worker_1",), daemon=True)
    t2 = threading.Thread(target=worker, args=("worker_2",), daemon=True)
    t1.start()
    t2.start()
    t1.join(timeout=3.0)
    t2.join(timeout=3.0)

    self.assertFalse(t1.is_alive())
    self.assertFalse(t2.is_alive())
    # Validation des résultats bornés : exactement une admission et un refus
    self.assertEqual(len(results), 2)
    admitted = [r for r in results if r[0] is True]
    rejected = [r for r in results if r[1] == "DENIED_OCCUPIED"]
    self.assertEqual(len(admitted), 1)
    self.assertEqual(len(rejected), 1)
    # L'oracle n'est pas vide : un émetteur a bien atteint le point d'entrelacement, un seul.
    self.assertEqual(len(passed), 1)
    self.assertEqual(len(self.service.receipts), 1)

  def test_simulated_crash_after_prepare(self):
    with self.assertRaises(RuntimeError):
      self.service.reserve(
          "client_fail",
          has_mandate=True,
          has_permission=True,
          simulate_crash=True,
      )

    # L'événement de préparation est tracé, mais aucun accusé ni admission n'existe
    self.assertIn("PREPARE:client_fail", self.service.events)
    self.assertNotIn("ADMITTED:client_fail", self.service.events)
    self.assertEqual(len(self.service.receipts), 0)
    self.assertFalse(self.service.is_occupied)

  def test_mandate_permission_matrix(self):
    for mandate, perm in [(False, False), (True, False), (False, True)]:
      ok, reason = self.service.reserve(
          "test_client", has_mandate=mandate, has_permission=perm
      )
      self.assertFalse(ok)
      self.assertEqual(reason, "DENIED_UNAUTHORIZED")
    self.assertEqual(self.service.events, [])
    self.assertEqual(self.service.receipts, [])
    self.assertFalse(self.service.is_occupied)
    ok, _ = self.service.reserve("test_client", True, True)
    self.assertTrue(ok)
    self.assertEqual(self.service.receipts, ["RECEIPT:test_client"])


if __name__ == "__main__":
  unittest.main()
