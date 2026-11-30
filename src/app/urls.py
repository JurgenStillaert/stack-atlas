from django.http import JsonResponse
from django.urls import include, path, re_path
from . import library
from . import application

from . import notebook, tutor, views

course_routes = [
    path("lessons/<slug:lesson_id>/activity", application.submit_activity),
    path("bootstrap", views.bootstrap),
    path("notebook", notebook.index),
    path("notebook/<slug:lesson_id>", notebook.entry),
    path("lessons/<slug:lesson_id>", views.lesson_detail),
    path("lessons/<slug:lesson_id>/draft", views.draft),
    path("lessons/<slug:lesson_id>/help", views.help_view),
    path("lessons/<slug:lesson_id>/tutor", tutor.tutor),
    path("lessons/<slug:lesson_id>/runs", views.new_run),
    path("quizzes/<slug:assessment_id>", views.quiz),
    path("quiz", views.quiz),
]

urlpatterns = [
    path("api/library", library.browse),
    path("api/library/install", library.install_catalog),
    path("api/library/import", library.import_package),
    path("api/courses/<slug:course_id>/assets/<path:filename>", library.asset),
    path("health", views.health),
    path("api/courses/<slug:course_id>/", include(course_routes)),
    path("api/", include(course_routes)),
    path("api/profile", views.select_profile),
    path("api/runs/<slug:run_id>", views.run_detail),
    path("api/runs/<slug:run_id>/stop", views.stop_run),
    re_path(r"^api(?:/.*)?$", lambda request: JsonResponse({"error": "Unknown API route."}, status=404)),
    re_path(r"^(?!assets/|.*\.[^/]+$).*$", views.shell),
]
