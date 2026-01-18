import redis, json, time,uuid
from django.core.management.base import BaseCommand
from django.db import transaction, connections # Note: 'connections' plural
from django.conf import settings

# Initialize Redis clients
start_db = redis.Redis(host=settings.REDIS_SERVER, port=settings.REDIS_PORT, db=1)
stage_db = redis.Redis(host=settings.REDIS_SERVER, port=settings.REDIS_PORT, db=2)
task_db = redis.Redis(host=settings.REDIS_SERVER, port=settings.REDIS_PORT, db=3)

START_QUEUE_KEY = "start_flow"
STAGE_QUEUE_KEY = "stage_update"
TASK_QUEUE_KEY = "flow_update"

class Command(BaseCommand):
    
    def add_arguments(self, parser):
        parser.add_argument('--interval', type=int, default=30, help="Scan interval in seconds")

    def handle(self, *args, **options):
        scan_interval = options['interval']
        self.stdout.write(self.style.SUCCESS(f"Starting db_operator with {scan_interval}s interval"))
        while True:
            try:
                self.update()
            except Exception as e:
                self.stdout.write(self.style.ERROR(f"Error during update: {e}"))
            time.sleep(scan_interval)

    def update(self):
        # 1. Start Flow
        item_start = start_db.lrange(START_QUEUE_KEY, 0, -1)
        if item_start:
            # Atomic clear: only remove the number of items we actually read
            start_db.ltrim(START_QUEUE_KEY, len(item_start), -1)
            self.create_stage(item_start)

        # 2. Stage Update
        item_stage = stage_db.lrange(STAGE_QUEUE_KEY, 0, -1)
        if item_stage:
            stage_db.ltrim(STAGE_QUEUE_KEY, len(item_stage), -1)
            # Assuming you have an update_stage method implemented
            # self.update_stage(item_stage)

        # 3. Task Update
        item_task = task_db.lrange(TASK_QUEUE_KEY, 0, -1)
        if item_task:
            task_db.ltrim(TASK_QUEUE_KEY, len(item_task), -1)
            # Assuming you have an update_task method implemented
            # self.update_task(item_task)
    #[json.loads(item) for item in item_start]

    def create_stage(self, item_start):
        items = [json.loads(item) for item in item_start]#self.create_update_items(item_start)
        cursor = connections['main'].cursor()

        for payload in items:
            try:
                # NORMALIZE: Django's UUIDField usually stores hex without dashes in SQLite
                raw_task_uuid = str(payload.get("task_id")).strip()
                task_uuid_hex = raw_task_uuid.replace('-', '') 
                
                root_jobs = payload.get("root", [])
                
                # 1. Map Stage Names to new generated UUIDs
                name_to_uuid = {name: str(uuid.uuid4()) for name in payload.keys() if name not in ["task_id", "root"]}
                
                # 2. Build Rows and Topology
                edges, rev_edges, stage_rows = {}, {}, []
                for stage_name, s_uuid in name_to_uuid.items():
                    val = payload[stage_name]
                    # Normalize generated UUIDs if needed, or keep dashes if your Stage model allows
                    s_uuid_clean = s_uuid.replace('-', '') 
                    
                    edges[s_uuid_clean] = [name_to_uuid[c].replace('-', '') for c in val.get("child", []) if c in name_to_uuid]
                    rev_edges[s_uuid_clean] = [name_to_uuid[p].replace('-', '') for p in val.get("parent", []) if p in name_to_uuid]

                    attr = "root" if stage_name in root_jobs else ("leaf" if not val.get("child") else "normal")

                    # The tuple for the SQL insert
                    stage_rows.append((
                        task_uuid_hex, # Used for the subquery SELECT id
                        s_uuid_clean,
                        stage_name,
                        val.get("purpose", ""),
                        attr,
                        json.dumps(val.get("input", [])),
                        json.dumps(val.get("output", []))
                    ))

                with transaction.atomic(using='main'):
                    # 3. Look up the internal integer ID first to be sure
                    cursor.execute("SELECT id FROM main_task WHERE uuid = %s", [task_uuid_hex])
                    res = cursor.fetchone()
                    
                    if not res:
                        # If still failing, try matching with dashes just in case
                        cursor.execute("SELECT id FROM main_task WHERE uuid = %s", [raw_task_uuid])
                        res = cursor.fetchone()
                    
                    if not res:
                        self.stdout.write(self.style.ERROR(f"Task {raw_task_uuid} NOT FOUND in DB."))
                        continue

                    internal_id = res[0]

                    # 4. Update Task Topology
                    cursor.execute("UPDATE main_task SET topology = %s WHERE id = %s", 
                                [json.dumps({"edges": edges, "rev_edges": rev_edges}), internal_id])

                    # 5. Bulk Insert Stages
                    # Use the internal_id directly to avoid further lookup issues
                    final_rows = [(internal_id,) + r[1:] for r in stage_rows]
                    
                    sql = """
                        INSERT INTO main_stage 
                        (job_id, uuid, name, purpose, node_attr, input, output, status, start_time, last_response_time)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, 'WAIT', datetime('now'), datetime('now'))
                    """
                    cursor.executemany(sql, final_rows)

                self.stdout.write(self.style.SUCCESS(f"Task {raw_task_uuid} linked successfully."))

            except Exception as e:
                self.stdout.write(self.style.ERROR(f"SQL Error: {e}"))