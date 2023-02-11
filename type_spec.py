from typing import TypedDict, Optional

# spec.affinity.podAntiAffinity is not allowed
# spec.nodeName is not allowed
PodV1PodTemplate = dict


class ResourceReservedSpec(TypedDict):
    """
        minimum amount of resources on each node that shouldn't be used by nodeFiller
    """
    memory: Optional[int]  # defaults to 0
    cpu: Optional[str]  # defaults to "0"


class NodesSpec(TypedDict):
    minNumber: Optional[int]  # defaults to 0
    maxNumber: Optional[int]  # defaults to infinity
    resourceReservedPerNode: ResourceReservedSpec


class MetricSpec(TypedDict):
    name: str
    multiplyingFactor: Optional[float]  # defaults to 1


class NodeFillerSpec(TypedDict):
    podTemplate: PodV1PodTemplate

    nodes: NodesSpec

    metric: MetricSpec
