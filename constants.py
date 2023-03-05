import enum

ANNOTATION_NAME_MANAGED_BY = 'node-filler-managed-by'

# Indicates whether a pod is currently the first and single pod to be deployed on a new node by a node filler. Mutable.
LABEL_NAME_FIRST_OF_NEW_NODE = 'node-filler-first-of-node'
# Makes sure 2 first pod of node are not deployed on the same node. Immutable.
LABEL_NAME_REPEL_FIRST_POD_OF_NODE = 'node-filler-first-pod-of-node-repel'

NO_NODE_ASSIGNED_LABEL = '_no_node_assigned'

NODE_FILLER_API_GROUP = 'louis-julien'
NODE_FILLER_API_VERSION = 'v1alpha1'
NODE_FILLER_RESOURCE_NAME = 'nodefiller'


class ComputeResource(enum.Enum):
    CPU = 'cpu'
    MEMORY = 'memory'
