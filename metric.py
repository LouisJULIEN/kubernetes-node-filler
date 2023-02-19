from datetime import datetime
from typing import TypedDict

from logger import node_filler_logger
from type_spec import RegisteredNodeFiller


class MetricEvaluation(TypedDict):
    metric_value: int
    minimum_pod_number_wanted_value: int
    metric_last_evaluated_at: str


def refresh_metric(a_node_filler: RegisteredNodeFiller) -> MetricEvaluation:
    node_filler_logger.debug('Updating metric')
    metric_name = a_node_filler['manifest']['spec']['metric']['name']
    metric_multiplying_factor = a_node_filler['manifest']['spec']['metric']['multiplyingFactor']

    metric_value = 4  # TODO: code this for real

    return {
        'metric_value': metric_value,
        'minimum_pod_number_wanted_value': round(metric_value * metric_multiplying_factor),
        'metric_last_evaluated_at': datetime.now().isoformat()
    }
