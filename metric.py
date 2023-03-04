from datetime import datetime
from typing import TypedDict, Optional

from logger import node_filler_logger
from type_spec import RegisteredNodeFiller
from kubernetes import client as kubernetes_client


class MetricEvaluation(TypedDict):
    metric_value: Optional[float]
    minimum_pod_number_wanted_value: Optional[int]
    metric_last_evaluated_at: str


def get_node_filler_metric_value(a_node_filler: RegisteredNodeFiller,
                                 kubernetes_api_client: kubernetes_client) -> MetricEvaluation:
    metric_name = a_node_filler['manifest']['spec']['metric']['name']
    metric_resource_type = a_node_filler['manifest']['spec']['metric']['resource_api_version']
    metric_type_plural = a_node_filler['manifest']['spec']['metric']['metric_type_plural']
    metric_namespace = a_node_filler['manifest']['spec']['metric']['namespace'] or a_node_filler['manifest'][
        'namespace']

    node_filler_logger.debug(f"Updating metric for node filler {a_node_filler['manifest']['name']}")

    metric_multiplying_factor = a_node_filler['manifest']['spec']['metric']['multiplyingFactor']

    metric_value = evaluate_metric(kubernetes_api_client,
                                   metric_namespace,
                                   metric_resource_type,
                                   metric_type_plural,
                                   metric_name)
    metric_value = 4.0  # TODO: remove once testing is done

    minimum_pod_number_wanted_value = None
    if metric_value is not None:
        minimum_pod_number_wanted_value = round(metric_value * metric_multiplying_factor)

    return {
        'metric_value': metric_value,
        'minimum_pod_number_wanted_value': minimum_pod_number_wanted_value,
        'metric_last_evaluated_at': datetime.now().isoformat()
    }


def evaluate_metric(kubernetes_api_client: kubernetes_client, namespace: str, resource_api_version: str,
                    metric_type_plural: str, name: str) -> \
        Optional[float]:
    (group, version) = resource_api_version.split('/')
    metric_type_plural = metric_type_plural.lower()
    metric_status = kubernetes_api_client.CustomObjectsApi().get_namespaced_custom_object_status(
        group, version, namespace, metric_type_plural, name)
    metric_value = metric_status['status']['currentValue']

    return metric_value
