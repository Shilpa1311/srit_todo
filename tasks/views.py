import json
from typing import Any

from django.contrib import messages
from django.http import HttpRequest, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render

from .forms import TaskForm
from .models import Task


def _task_data(task: Task) -> dict[str, Any]:
    return {
        "id": task.pk,
        "title": task.title,
        "description": task.description,
        "completed": task.completed,
        "due_date": task.due_date.isoformat() if task.due_date else None,
        "created_at": task.created_at.isoformat(),
    }


def _json_body(request: HttpRequest) -> tuple[dict[str, Any] | None, JsonResponse | None]:
    try:
        data = json.loads(request.body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return None, JsonResponse({"error": "Request body must contain valid JSON."}, status=400)

    if not isinstance(data, dict):
        return None, JsonResponse({"error": "JSON body must be an object."}, status=400)

    return data, None


def _method_not_allowed(allowed_methods: tuple[str, ...]) -> JsonResponse:
    response = JsonResponse({"error": "Method not allowed."}, status=405)
    response["Allow"] = ", ".join(allowed_methods)
    return response


def task_list(request: HttpRequest):
    tasks = Task.objects.order_by("-created_at")
    return render(
        request,
        "tasks/task_list.html",
        {
            "tasks": tasks,
            "total_count": tasks.count(),
            "completed_count": tasks.filter(completed=True).count(),
            "pending_count": tasks.filter(completed=False).count(),
        },
    )


def task_detail(request: HttpRequest, pk: int):
    task = get_object_or_404(Task, pk=pk)
    return render(request, "tasks/task_detail.html", {"task": task})


def task_create(request: HttpRequest):
    form = TaskForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        task = form.save()
        messages.success(request, "Task created successfully.")
        return redirect("tasks:detail", pk=task.pk)
    return render(request, "tasks/task_form.html", {"form": form, "title": "Create task"})


def task_edit(request: HttpRequest, pk: int):
    task = get_object_or_404(Task, pk=pk)
    form = TaskForm(request.POST or None, instance=task)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Task updated successfully.")
        return redirect("tasks:detail", pk=task.pk)
    return render(
        request,
        "tasks/task_form.html",
        {"form": form, "task": task, "title": "Change task"},
    )


def task_delete(request: HttpRequest, pk: int):
    task = get_object_or_404(Task, pk=pk)
    if request.method == "POST":
        task.delete()
        messages.success(request, "Task deleted successfully.")
        return redirect("tasks:list")
    return render(request, "tasks/task_confirm_delete.html", {"task": task})


def api_task_list(request: HttpRequest) -> JsonResponse:
    if request.method == "GET":
        return JsonResponse(
            [_task_data(task) for task in Task.objects.order_by("-created_at")],
            safe=False,
        )

    if request.method != "POST":
        return _method_not_allowed(("GET", "POST"))

    data, error = _json_body(request)
    if error:
        return error

    form = TaskForm(data)
    if not form.is_valid():
        return JsonResponse({"errors": form.errors.get_json_data()}, status=400)

    task = form.save()
    return JsonResponse(_task_data(task), status=201)


def api_task_detail(request: HttpRequest, pk: int) -> JsonResponse:
    if request.method not in ("GET", "PUT", "PATCH", "DELETE"):
        return _method_not_allowed(("GET", "PUT", "PATCH", "DELETE"))

    task = Task.objects.filter(pk=pk).first()
    if task is None:
        return JsonResponse({"error": "Task not found."}, status=404)

    if request.method == "GET":
        return JsonResponse(_task_data(task))

    if request.method == "DELETE":
        task.delete()
        return JsonResponse({"message": "Task deleted successfully."})

    data, error = _json_body(request)
    if error:
        return error

    if request.method == "PATCH":
        data = {
            "title": task.title,
            "description": task.description,
            "completed": task.completed,
            "due_date": task.due_date.isoformat() if task.due_date else "",
            **data,
        }

    form = TaskForm(data, instance=task)
    if not form.is_valid():
        return JsonResponse({"errors": form.errors.get_json_data()}, status=400)

    task = form.save()
    return JsonResponse(_task_data(task))
