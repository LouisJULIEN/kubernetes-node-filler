from pod_number_computation import determine_supernumerary_nodes


def test_2_solutions_determine_supernumerary_nodes():
    input = {
        'minimumPodNumberWantedValue': 10,
        'currentlyCreatedPodNumber': 28,
        'managedNodes': {
            'a': {'total': 1},
            'b': {'total': 2},
            'c': {'total': 3},
            'd': {'total': 4},
            'e': {'total': 5},
            'f': {'total': 6},
            'g': {'total': 7},
        }
    }

    node_to_empty = determine_supernumerary_nodes(input)
    assert sorted(node_to_empty) == sorted(['a', 'b', 'd', 'e', 'f'])
    # Keeps only 'c' and 'g'. 'd' and 'f' only is also possible but not picked by algo - which is wanted.


def test_not_enough_nodes_determine_supernumerary_nodes():
    input = {
        'minimumPodNumberWantedValue': 10,
        'currentlyCreatedPodNumber': 6,
        'managedNodes': {
            'a': {'total': 1},
            'b': {'total': 2},
            'c': {'total': 3},
        }
    }

    node_to_empty = determine_supernumerary_nodes(input)
    assert sorted(node_to_empty) == sorted([])
