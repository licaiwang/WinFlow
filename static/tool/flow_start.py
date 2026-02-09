import argparse
import logging
import time
import os
import json
import stat
import redis

def send_to_redis(obj):
    redis_host = "127.0.0.1"
    port = 8888
    redis_db = 1
    key = "start_flow"
    try:
        r = redis.Redis(host=redis_host,port=port,db=redis_db)
        js_string = json.dumps(obj)
        r.rpush(key,js_string)
    except Exception as e:
        raise ValueError

def setup_logger(uuid):
    if not os.path.exists('logs'):
        os.makedirs('logs')
    logger = logging.getLogger('FlowStart')
    logger.setLevel(logging.INFO)
    # 避免重複添加 handler (如果多次調用)
    if not logger.handlers:
        file_handler = logging.FileHandler(f'logs/flow_{uuid}.log')
        formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    return logger

def create_stage_structure(stage_path):
    """建立 Stage 下的 input, output 以及 run.sh"""
    os.makedirs(os.path.join(stage_path, 'input'), exist_ok=True)
    os.makedirs(os.path.join(stage_path, 'output'), exist_ok=True)
    
    sh_path = os.path.join(stage_path, 'run.sh')
    # 寫入 shell script 內容
    with open(sh_path, 'w') as f:
        f.write("#!/bin/bash\n")
        f.write("cd \"$(dirname \"$0\")\"\n")
        f.write("touch output/done\n")
        f.write("echo \"Done file created in $(pwd)/output\"\n")
    
    # 給予 run.sh 執行權限 (chmod +x)
    st = os.stat(sh_path)
    os.chmod(sh_path, st.st_mode | stat.S_IEXEC)

def demo(working_area, uuid, logger):
    logger.info("開始執行 Demo 模式：建立資料結構")
    # flow_tree.json
    flow_tree = {"task_id":str(uuid),"root":["demoFlow1_Stage1"]}
    # 1. 建立 uuid 檔案
    base_path = os.path.abspath(working_area)
    os.makedirs(base_path, exist_ok=True)
    with open(os.path.join(base_path,uuid), 'w') as f:
        pass

    # 2. 定義 Demo 流程結構
    # 格式：{流程名: 階段數量}
    flows = {
        "demoFlow1": 4,
        "demoFlow2": 1,
        "demoFlow3": 7
    }

    demo_root = os.path.join(base_path, 'demo')
    
    for flow_name, stage_count in flows.items():
        for i in range(1, stage_count + 1):
            stage_name = f"{flow_name}_Stage{i}"
            stage_path = os.path.join(demo_root, flow_name, stage_name)
            logger.info(f"正在建立路徑: {stage_path}")
            create_stage_structure(stage_path)
            if i > 1:
                last_stage = f"{flow_name}_Stage{(i-1)}"
            else:
                last_stage = ""
            next_stage = f"{flow_name}_Stage{(i+1)}"
            if i < 5:
                flow_tree[stage_name] = {
                    "purpose":flow_name,
                    "parent":[last_stage],
                    "child":[next_stage],
                    "input":[f"{base_path}/{flow_name}/{last_stage}/output/done"],
                    "output":[f"{base_path}/{flow_name}/{stage_name}/output/done"]
                }
            elif i == 5:
                flow_tree[stage_name] = {
                    "purpose":flow_name,
                    "parent":["demoFlow3_Stage1",last_stage],
                    "child":[next_stage,"demoFlow3_Stage7"],
                    "input":[f"{base_path}/{flow_name}/demoFlow3_Stage1/output/done",f"{base_path}/{flow_name}/{last_stage}/output/done"],
                    "output":[f"{base_path}/{flow_name}/{stage_name}/output/done"]
                }
                #flow_tree["demoFlow3_Stage1"]["child"].append(stage_name)
            elif i == 6:
                flow_tree[stage_name] = {
                    "purpose":flow_name,
                    "parent":[last_stage],
                    "child":[],
                    "input":[f"{base_path}/{flow_name}/{last_stage}/output/done"],
                    "output":[f"{base_path}/{flow_name}/{stage_name}/output/done"]
                }
            elif i == 7:
                flow_tree[stage_name] = {
                    "purpose":flow_name,
                    "parent":["demoFlow3_Stage5"],
                    "child":[],
                    "input":[f"{base_path}/{flow_name}/demoFlow3_Stage5/output/done"],
                    "output":[f"{base_path}/{flow_name}/{stage_name}/output/done"]
                }
    flow_tree["demoFlow3_Stage1"]["child"].append("demoFlow3_Stage5")
    with open(os.path.join(base_path,"flow_tree.json"), 'w') as f:
        json.dump(flow_tree,f,indent=4)
    send_to_redis(flow_tree)

def main():
    parser = argparse.ArgumentParser(description="啟動流程控制程式")
    parser.add_argument('--purpose', required=True, help='執行的目的')
    parser.add_argument('--uuid', required=True, help='任務的唯一識別碼')
    parser.add_argument('--working_area', required=True, help='工作區域路徑')
    
    args = parser.parse_args()
    logger = setup_logger(args.uuid)
    
    logger.info("=== 程式啟動 ===")
    logger.info(f"Purpose: {args.purpose}")
    logger.info(f"UUID: {args.uuid}")
    logger.info(f"Working Area: {args.working_area}")

    try:
        # 偵測到 purpose == demo 時執行
        if args.purpose.lower() == 'demo':
            demo(args.working_area, args.uuid, logger)
        else:
            logger.info(f"執行一般任務: {args.purpose}")
            time.sleep(1) 

        logger.info("執行成功完成")
    except Exception as e:
        logger.error(f"執行過程中出錯: {str(e)}", exc_info=True)
    finally:
        logger.info("=== 程式結束 ===")

if __name__ == "__main__":
    main()