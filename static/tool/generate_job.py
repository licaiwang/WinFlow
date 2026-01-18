


def collect_stage(target_dir):
    """
    collect all .*winflow.json" and generate topology for server
    ex:
    example of .*winflow.json"
        {
            name = "Test Stage1"
            purpose = "this is a test purpise"
            node_attr = "root"
            input = ["input1.txt","input2.txt"]
            output = ["output1.txt","output2.txt"]
        }
    """
    collect_target = ".*winflow.json"
