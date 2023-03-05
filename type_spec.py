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
    resourceApiVersion: str
    metricTypePlural: str  # is lowercased later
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
    metricValue: Optional[float]
    minimumPodNumberWantedValue: Optional[int]
    metricLastEvaluatedAt: Optional[str]

    currentlyCreatedPodNumber: int
    firstPodsOfNodeNumber: int
    managedNodes: List[str]


class RegisteredNodeFiller(TypedDict):
    manifest: NodeFillerManifest
    status: Optional[NodeFillerStatus]


AllRegisteredNodeFiller = Dict[str, RegisteredNodeFiller]
