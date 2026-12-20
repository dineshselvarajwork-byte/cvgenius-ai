from django.urls import path
from . import views

urlpatterns = [
    # Home
    path('', views.home, name='home'),

    # Resume Analyzer
    path('analyzer/', views.analyzer_page, name='analyzer'),
    path('analyze/', views.analyze_resume, name='analyze_resume'),

    # Job Description Matching
    path('jd-match/', views.jd_match_page, name='jd_match'),
    path('jd-match/analyze/', views.analyze_jd_match, name='analyze_jd_match'),

    # Resume Builder
    path('builder/', views.builder_page, name='builder'),
    path('builder/preview/', views.builder_preview, name='builder_preview'),
    path('builder/download/', views.builder_download, name='builder_download'),

    # API
    path('api/analyze/', views.analyze_resume_api, name='api_analyze'),
    path('api/jd-match/', views.jd_match_api, name='api_jd_match'),
]