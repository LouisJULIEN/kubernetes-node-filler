from typing import TypedDict, Optional, Dict

# spec.affinity.podAntiAffinity is not allowed
# spec.nodeName is not allowed
# nodeSelector is however highly encouraged to avoid deploying pod
PodV1PodTemplate = dict


class ResourceReservedSpec(TypedDict):
    """
        minimum amount of resources on each node that shouldn't be used by nodeFiller
    """
    memory: Optional[str]  # defaults to "0"
    cpu: Optional[str]  # defaults to "0"


class NodesSpec(TypedDict):
    minNumber: Optional[int]  # defaults to 0
    maxNumber: Optional[int]  # defaults to infinity
    resourceReservedPerNode: ResourceReservedSpec


class MetricSpec(TypedDict):
    name: str
    # multiplyingFactor defaults to 1. Result of metric_value * multiplyingFactor is rounded to closest
    multiplyingFactor: Optional[float]


class NodeFillerSpec(TypedDict):
    uuid: str
    namespace: str

    podTemplate: PodV1PodTemplate

    nodes: NodesSpec

    metric: MetricSpec


class NodeFillerStatus(TypedDict):
    metric_value: Optional[int]
    minimum_pod_number_wanted_value: Optional[int]
    metric_last_evaluated_at: Optional[str]
    currently_running_pod_number: Optional[int]


class RegisteredNodeFiller(TypedDict):
    spec: NodeFillerSpec
    status: Optional[NodeFillerStatus]


AllRegisteredNodeFiller = Dict[str, RegisteredNodeFiller]
