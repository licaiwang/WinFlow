import uuid,os
import subprocess as sb
from django.conf import settings
from django.db import models

APP_LABEL = "main"

class Task(models.Model):
    owner = models.CharField(max_length=100)
    status = models.CharField(max_length=20)
    working_area = models.CharField(max_length=9999)
    purpose = models.CharField(max_length=100,default="")
    tag = models.CharField(max_length=9999,default="")
    start_time = models.DateTimeField(auto_now=True)
    last_response_time = models.DateTimeField(auto_now=True)
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    """
    {
        # uuid1's children is uuid3
        "edges": {
            "uuid1": ["uuid3"],
            "uuid2": ["uuid4", "uuid7"],
            "uuid4": ["uuid5", "uuid7"]
        }
        # uuid3's parent is uuid1
        "rev_edges": { 
            "uuid3": ["uuid1"],
            "uuid4": ["uuid2"],
            "uuid5": ["uuid4"]
            "uuid7": ["uuid4","uuid2"]
        }
    }
    """
    topology = models.JSONField(default=dict)

    def get_stage_parents(self, target_uuid):
        return self.topology.get('rev_edges', {}).get(target_uuid, [])

    def get_stage_children(self, target_uuid):
        return self.topology.get('edges', {}).get(target_uuid, [])

    def start(self):
        """
            Modify your own start logic Here! 
            If you dont want to make change. 
            Ensure flow_start.py create currect flow_tree.json 
        """
        script_dir = settings.FLOW_START_DIR
        script_path = f"{script_dir}/start_{self.uuid}.sh"
        tool_path =  f"{settings.TOOL_DIR}/flow_start.py"
        cmd = "#!/bin/bash\n"
        cmd += f"cd {script_dir}\n"
        cmd += f"python3 {tool_path} --purpose {self.purpose} --uuid {self.uuid} --working_area {self.working_area}"
        with open(script_path,'w') as f:
            f.writelines(cmd)
        os.chmod(script_path, 0o777)
        sb.Popen([script_path])

    class Meta:
        app_label = APP_LABEL

class Stage(models.Model):
    job = models.ForeignKey(Task,on_delete=models.CASCADE)
    status = models.CharField(max_length=20,default="WAIT")
    name = models.CharField(max_length=100)
    purpose = models.CharField(max_length=100,default="")
    # here we use root/normal/leaf
    node_attr = models.CharField(max_length=100,default="normal")
    input = models.JSONField(default=list)
    output = models.JSONField(default=list)
    start_time = models.DateTimeField(auto_now=True)
    last_response_time = models.DateTimeField(auto_now=True)
    uuid = models.UUIDField(editable=False, unique=True)
    class Meta:
        app_label = APP_LABEL


