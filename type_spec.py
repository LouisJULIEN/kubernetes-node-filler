from typing import TypedDict, Optional, Dict, List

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
    pods: Optional[int]  # defaults to 0


class NodesSpec(TypedDict):
    minNumber: Optional[int]  # defaults to 0
    maxNumber: Optional[int]  # defaults to infinity
    resourceReservedPerNode: ResourceReservedSpec


class MetricSpec(TypedDict):
    name: str
    namespace: Optional[str]
    resource_api_version: str
    metric_type_plural: str # lowercase
    # multiplyingFactor defaults to 1. Result of metric_value * multiplyingFactor is rounded to closest
    multiplyingFactor: Optional[float]


class NodeFillerSpec(TypedDict):
    podTemplate: PodV1PodTemplate
    nodes: NodesSpec
    metric: MetricSpec


class NodeFillerManifest(TypedDict):
    uid: str
    name: str
    namespace: str
    spec: NodeFillerSpec


class NodeFillerStatus(TypedDict):
    metric_value: Optional[float]
    minimum_pod_number_wanted_value: Optional[int]
    metric_last_evaluated_at: Optional[str]

    currently_running_pod_number: int
    non_attributed_first_pods_number: int
    managed_nodes: List[str]


class RegisteredNodeFiller(TypedDict):
    manifest: NodeFillerManifest
    status: Optional[NodeFillerStatus]


AllRegisteredNodeFiller = Dict[str, RegisteredNodeFiller]
