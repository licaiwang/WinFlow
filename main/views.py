from django.shortcuts import render, redirect
from django.views.decorators.csrf import csrf_exempt
from .models import Task
from datetime import datetime
from zoneinfo import ZoneInfo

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



def monitor_all_task():
    return

def monitor_single_task():
    return

## Interface ##


