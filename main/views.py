from django.shortcuts import render, redirect,get_object_or_404
from django.views.decorators.csrf import csrf_exempt
from .models import Task,Stage
from datetime import datetime
from zoneinfo import ZoneInfo
import json

@csrf_exempt
def create_task(request):
    # 從 Session 取得暫存資料
    if 'temp_tasks' not in request.session:
        request.session['temp_tasks'] = []

    if request.method == "POST":
        action = request.POST.get('action')

        if action == 'preview':
            # 新增一筆到列表
            new_entry = {
                'purpose': request.POST.get('purpose', ''),
                'tag': request.POST.get('tag', ''),
                'working_area': request.POST.get('working_area', ''),
                'staged_at': datetime.now(ZoneInfo("Asia/Taipei")).strftime('%H:%M:%S'),
            }
            # 注意：Django session 修改列表需要手動標記 modified
            tasks = request.session['temp_tasks']
            tasks.append(new_entry)
            request.session['temp_tasks'] = tasks
            request.session.modified = True

        elif action == 'delete_one':
            # 根據索引刪除特定的一筆
            idx = int(request.POST.get('index'))
            tasks = request.session['temp_tasks']
            if 0 <= idx < len(tasks):
                tasks.pop(idx)
                request.session['temp_tasks'] = tasks
                request.session.modified = True

        elif action == 'confirm_all':
            # 全部存入資料庫
            tasks = request.session.pop('temp_tasks', [])
            for t in tasks:
                t.pop('staged_at', None)
                task = Task.objects.create(
                    owner=request.user.username if request.user.is_authenticated else "anon",
                    **t
                )
                task.start()
                
        return redirect('create_task')
    return render(request, 'create_task.html', {'temp_tasks': request.session.get('temp_tasks', [])})

def monitor_all_task(request):
    tasks = Task.objects.all().order_by('-start_time').prefetch_related('stage_set')
    
    for task in tasks:
        summary = {'WAIT': 0, 'DONE': 0, 'RUN': 0, 'FAIL': 0}
        for stage in task.stage_set.all():
            if stage.status == 'WAIT':
                summary['WAIT'] += 1
            elif stage.status == 'DONE':
                summary['DONE'] += 1
            elif stage.status == 'RUN':
                summary['RUN'] += 1
            elif stage.status == 'FAIL':
                summary['FAIL'] += 1
        task.stage_summary = summary
        
    return render(request, 'monitor_all.html', {'tasks': tasks})

def task_detail_view(request, task_id):
    # 撈出 Task，並預刷所有的 Stage 避免 N+1 Query
    print("Task fields:", [f.name for f in Task._meta.get_fields()])
    print("Stage fields:", [f.name for f in Stage._meta.get_fields()])
    task = get_object_or_404(Task, uuid=task_id)
    all_stages = task.stage_set.all() # 這裡拿到了該 Task 下的所有 Stage 物件
    
    # 把 Stage 物件帶進去產生 Mermaid 語法
    mermaid_chart = task.get_mermaid_chart(all_stages)
    
    # Serialize stages for JS to avoid syntax errors in template
    stages_data = []
    for stage in all_stages:
        stages_data.append({
            "uuid_clean": str(stage.uuid).replace('-', '').lower(),
            "name": stage.name,
            "status": stage.status,
            "node_attr": stage.node_attr,
            "purpose": stage.purpose,
            "last_response": stage.last_response_time.strftime('%Y-%m-%d %H:%M:%S') if stage.last_response_time else "-",
            "input": stage.input
        })

    context = {
        'task': task,
        'stages': all_stages, # 之後在頁面下方列出清單也會用到
        'mermaid_chart': mermaid_chart,
        'stages_json': json.dumps(stages_data),
    }
    return render(request, 'task_detail.html', context)

## Interface ##
