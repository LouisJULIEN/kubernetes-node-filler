from datetime import datetime
from typing import TypedDict, Optional

from logger import node_filler_logger
from type_spec import RegisteredNodeFiller
from kubernetes import client as kubernetes_client


class MetricEvaluation(TypedDict):
    metric_value: Optional[float]
    minimum_pod_number_wanted_value: int
    metric_last_evaluated_at: str


def refresh_metric(a_node_filler: RegisteredNodeFiller, kubernetes_api_client: kubernetes_client) -> MetricEvaluation:
    node_filler_logger.debug('Updating metric')
    metric_name = a_node_filler['manifest']['spec']['metric']['name']
    metric_resource_type = a_node_filler['manifest']['spec']['metric']['resource_api_version']
    metric_type_plural = a_node_filler['manifest']['spec']['metric']['metric_type_plural']
    metric_namespace = a_node_filler['manifest']['spec']['metric']['namespace'] or a_node_filler['manifest'][
        'namespace']

    metric_multiplying_factor = a_node_filler['manifest']['spec']['metric']['multiplyingFactor']

    metric_value = evaluate_metric(kubernetes_api_client,
                                   metric_namespace,
                                   metric_resource_type,
                                   metric_type_plural,
                                   metric_name)
    metric_value = 4.0 # TODO: remove once testing is done

    return {
        'metric_value': metric_value,
        'minimum_pod_number_wanted_value': round(metric_value * metric_multiplying_factor),
        'metric_last_evaluated_at': datetime.now().isoformat()
    }


def evaluate_metric(kubernetes_api_client: kubernetes_client, namespace: str, resource_api_version: str,
                    metric_type_plural: str, name: str) -> \
        Optional[float]:
    (group, version) = resource_api_version.split('/')
    metric_type_plural = metric_type_plural.lower()
    print(group,
          version,
          namespace,
          "DatadogMetrics",
          name)
    metric_status = kubernetes_api_client.CustomObjectsApi().get_namespaced_custom_object_status(
        group, version, namespace, metric_type_plural, name)
    metric_value = metric_status['status']['currentValue']

    return metric_value
