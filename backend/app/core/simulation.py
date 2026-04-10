import uuid
from typing import Any, Optional

from netra import Netra
from netra.simulation.models import TaskResult
from netra.simulation.task import BaseTask

from agent.agent import get_response


class BookingSimulationTask(BaseTask):
	"""Bridges Netra simulation inputs to the booking agent."""

	def run(self, message: str, session_id: Optional[str] = None) -> TaskResult:
		thread_id = session_id or uuid.uuid4().hex
		Netra.set_session_id(thread_id)
		response = get_response(message, thread_id)
		return TaskResult(message=response, session_id=thread_id)


def run_booking_simulation(
	dataset_id: str,
	name: Optional[str] = None,
	context: Optional[dict[str, Any]] = None,
	max_concurrency: int = 5,
) -> dict[str, Any]:
	"""Runs a Netra simulation using the booking agent task."""
	simulation_client = getattr(Netra, "simulation", None)
	if simulation_client is None:
		raise RuntimeError("Simulation client is not initialized. Check Netra setup.")

	simulation_name = name or f"booking-sim-{dataset_id[:8]}"
	result = simulation_client.run_simulation(
		name=simulation_name,
		dataset_id=dataset_id,
		task=BookingSimulationTask(),
		context=context or {},
		max_concurrency=max_concurrency,
	)

	if result is None:
		raise RuntimeError("Simulation run failed")

	return {
		"simulation_name": simulation_name,
		"dataset_id": dataset_id,
		"result": result,
	}
