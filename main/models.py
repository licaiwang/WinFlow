import os,uuid
import subprocess as sb
from django.conf import settings
from django.db import models

APP_LABEL = "main"

class TaskAPP():
    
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

    def get_mermaid_chart(self, stages_queryset):
        # 1. 標準化 Stage Map (Key 無橫槓)
        stage_map = {str(s.uuid).replace("-", "").lower(): s for s in stages_queryset}
        
        lines = [
            "graph LR",
            "  classDef WAIT fill:#f0f0f0,stroke:#d1d1d1,color:#333;",
            "  classDef RUNNING fill:#017bff,stroke:#0056b3,color:#fff;",
            "  classDef SUCCESS fill:#2eb82e,stroke:#1e7e34,color:#fff;",
            "  classDef FAILED fill:#ff3b30,stroke:#a90202,color:#fff;"
        ]

        # 2. 先把所有存在的 Stage 節點都定義出來 (避免孤立節點消失)
        for clean_id, stage in stage_map.items():
            lines.append(f'  {clean_id}("{stage.name}")')
            # 加入點擊事件
            lines.append(f'  click {clean_id} call showStageDetail("{clean_id}")')
            # 加上狀態顏色 Class
            lines.append(f"  class {clean_id} {stage.status.upper()}")

        # 3. 根據 topology 畫連線
        edges = self.topology.get('edges', {})
        for parent_uuid, children in edges.items():
            p_id = str(parent_uuid).replace("-", "").lower()
            for child_uuid in children:
                c_id = str(child_uuid).replace("-", "").lower()
                # 只有當兩個節點都有 ID 時才連線
                lines.append(f"  {p_id} --> {c_id}")

        return "\n".join(lines)


class Task(models.Model,TaskAPP):
    owner = models.CharField(max_length=100)
    status = models.CharField(max_length=20)
    working_area = models.CharField(max_length=9999)
    purpose = models.CharField(max_length=100,default="")
    tag = models.CharField(max_length=9999,default="")
    start_time = models.DateTimeField(auto_now=True)
    last_response_time = models.DateTimeField(auto_now=True)
    uuid = models.UUIDField(default=uuid.uuid4,unique=True)
    topology = models.JSONField(default=dict)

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


