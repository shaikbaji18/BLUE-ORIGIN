from django.urls import path
from examinations import views

urlpatterns = [
    path('instructions/', views.instructions_view, name='instructions'),
    path('exam/start/', views.exam_start_view, name='start'),
    path('exam/live/', views.exam_live_view, name='live'),
    path('exam/submit/', views.exam_submit_view, name='submit'),
    path('api/exam/save-answer/', views.save_answer_api, name='save_answer'),
]

