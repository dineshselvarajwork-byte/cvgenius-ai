import re

from dataclasses import asdict
from django.views.decorators.csrf import csrf_exempt
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render, redirect
from django.contrib import messages

from .analyzer import analyze
from .jd_matcher import match
from .resume_builder import TEMPLATES, resume_from_form, render_pdf


MAX_UPLOAD_SIZE = 8 * 1024 * 1024  # 8 MB


# ==============================
# HOME PAGE
# ==============================

def home(request):
    return render(request, 'home.html')


# ==============================
# RESUME ANALYZER
# ==============================

def analyzer_page(request):
    return render(request, 'analyzer.html')


def analyze_resume(request):

    if request.method != 'POST':
        return redirect('analyzer')

    resume_file = request.FILES.get('resume')

    if not resume_file:
        messages.error(request, 'Please upload your resume.')
        return redirect('analyzer')

    filename = resume_file.name.lower()

    if not filename.endswith(('.pdf', '.docx')):
        messages.error(request, 'Only PDF and DOCX files are supported.')
        return redirect('analyzer')

    if resume_file.size > MAX_UPLOAD_SIZE:
        messages.error(request, 'File size must be less than 8 MB.')
        return redirect('analyzer')

    try:
        result = analyze(resume_file)

        return render(
            request,
            'results.html',
            {'r': result}
        )

    except ValueError as error:
        messages.error(request, str(error))
        return redirect('analyzer')

    except Exception as error:
        print('Resume analysis error:', repr(error))
        messages.error(
            request,
            'Something went wrong while analyzing your resume.'
        )
        return redirect('analyzer')


# ==============================
# JOB DESCRIPTION MATCHER
# ==============================

def jd_match_page(request):
    return render(request, 'jd_match.html')


def analyze_jd_match(request):

    if request.method != 'POST':
        return redirect('jd_match')

    resume_file = request.FILES.get('resume')
    jd_text = request.POST.get('jd_text', '').strip()

    if not resume_file:
        messages.error(request, 'Please upload your resume.')
        return redirect('jd_match')

    if not resume_file.name.lower().endswith(('.pdf', '.docx')):
        messages.error(request, 'Only PDF and DOCX files are supported.')
        return redirect('jd_match')

    if resume_file.size > MAX_UPLOAD_SIZE:
        messages.error(request, 'File size must be less than 8 MB.')
        return redirect('jd_match')

    if not jd_text:
        messages.error(request, 'Please enter the job description.')
        return redirect('jd_match')

    try:
        result = match(resume_file, jd_text)

        return render(
            request,
            'jd_match_result.html',
            {'r': result}
        )

    except ValueError as error:
        messages.error(request, str(error))
        return redirect('jd_match')

    except Exception as error:
        print('JD matching error:', repr(error))
        messages.error(
            request,
            'Something went wrong while matching your resume.'
        )
        return redirect('jd_match')


# ==============================
# RESUME BUILDER
# ==============================

def builder_page(request):
    return render(request, 'builder.html', {
        'templates': TEMPLATES
    })


def builder_preview(request):

    if request.method != 'POST':
        return redirect('builder')

    data = resume_from_form(request.POST)
    template = request.POST.get('template', 'modern')

    if not data.name:
        messages.error(request, 'Please enter your name.')
        return redirect('builder')

    if template not in TEMPLATES:
        template = 'modern'

    return render(request, 'builder_preview.html', {
        'data': data,
        'template': template,
        'templates': TEMPLATES
    })


def builder_download(request):

    if request.method != 'POST':
        return redirect('builder')

    data = resume_from_form(request.POST)
    template = request.POST.get('template', 'modern')

    if not data.name:
        messages.error(request, 'Please enter your name.')
        return redirect('builder')

    if template not in TEMPLATES:
        template = 'modern'

    pdf_bytes = render_pdf(data, template=template)

    safe_name = re.sub(
        r'[^A-Za-z0-9_-]+',
        '_',
        data.name
    ).strip('_')

    safe_name = safe_name or 'resume'

    response = HttpResponse(
        pdf_bytes,
        content_type='application/pdf'
    )

    response['Content-Disposition'] = (
        f'attachment; filename="{safe_name}_{template}.pdf"'
    )

    return response


# ==============================
# RESUME ANALYZER API
# ==============================

@csrf_exempt
def analyze_resume_api(request):

    if request.method != 'POST':
        return JsonResponse({
            'success': False,
            'message': 'Only POST requests are allowed.'
        }, status=405)

    resume_file = request.FILES.get('resume')

    if not resume_file:
        return JsonResponse({
            'success': False,
            'message': 'Please upload your resume.'
        }, status=400)

    filename = resume_file.name.lower()

    if not filename.endswith(('.pdf', '.docx')):
        return JsonResponse({
            'success': False,
            'message': 'Only PDF and DOCX files are supported.'
        }, status=400)

    if resume_file.size > MAX_UPLOAD_SIZE:
        return JsonResponse({
            'success': False,
            'message': 'File size must be less than 8 MB.'
        }, status=400)

    try:
        result = analyze(resume_file)

        return JsonResponse({
            'success': True,
            'message': 'Resume analyzed successfully.',
            'data': result
        })

    except ValueError as error:
        return JsonResponse({
            'success': False,
            'message': str(error)
        }, status=400)

    except Exception as error:
        print('API analysis error:', repr(error))

        return JsonResponse({
            'success': False,
            'message': 'Something went wrong while analyzing your resume.'
        }, status=500)
@csrf_exempt
def jd_match_api(request):

    if request.method != 'POST':
        return JsonResponse({
            'success': False,
            'message': 'Only POST requests are allowed.'
        }, status=405)

    jd_text = request.POST.get('jd_text', '').strip()
    resume_file = request.FILES.get('resume')
    resume_text = request.POST.get('resume_text', '').strip()

    if not jd_text:
        return JsonResponse({
            'success': False,
            'message': 'Please provide a job description.'
        }, status=400)

    if resume_file:
        if not resume_file.name.lower().endswith(('.pdf', '.docx')):
            return JsonResponse({
                'success': False,
                'message': 'Only PDF and DOCX files are supported.'
            }, status=400)

        if resume_file.size > MAX_UPLOAD_SIZE:
            return JsonResponse({
                'success': False,
                'message': 'File size must be less than 8 MB.'
            }, status=400)

    elif not resume_text:
        return JsonResponse({
            'success': False,
            'message': 'Please upload a resume or provide resume text.'
        }, status=400)

    try:
        result = match(resume_file if resume_file else resume_text, jd_text)

        return JsonResponse({
            'success': True,
            'message': 'Job description matching completed.',
            'data': asdict(result)
        })

    except ValueError as error:
        return JsonResponse({
            'success': False,
            'message': str(error)
        }, status=400)

    except Exception as error:
        print('JD Match API error:', repr(error))

        return JsonResponse({
            'success': False,
            'message': 'Something went wrong while matching.'
        }, status=500)

    @csrf_exempt
    def jd_match_api(request):
         if request.method != 'POST':
             return JsonResponse({
                'success': False,
                'message': 'Only POST requests are allowed.'
            }, status=405)

    jd_text = request.POST.get('jd_text', '').strip()
    resume_file = request.FILES.get('resume')
    resume_text = request.POST.get('resume_text', '').strip()

    if not jd_text:
        return JsonResponse({
            'success': False,
            'message': 'Please provide a job description.'
        }, status=400)

    if resume_file:
        if not resume_file.name.lower().endswith(('.pdf', '.docx')):
            return JsonResponse({
                'success': False,
                'message': 'Only PDF and DOCX files are supported.'
            }, status=400)

        if resume_file.size > MAX_UPLOAD_SIZE:
            return JsonResponse({
                'success': False,
                'message': 'File size must be less than 8 MB.'
            }, status=400)

    elif not resume_text:
        return JsonResponse({
            'success': False,
            'message': 'Please upload a resume or provide resume text.'
        }, status=400)

    try:
        result = match(
            resume_file if resume_file else resume_text,
            jd_text
        )

        return JsonResponse({
            'success': True,
            'message': 'Job description matching completed.',
            'data': asdict(result)
        })

    except ValueError as error:
        return JsonResponse({
            'success': False,
            'message': str(error)
        }, status=400)

    except Exception as error:
        print('JD Match API error:', repr(error))

        return JsonResponse({
            'success': False,
            'message': 'Something went wrong while matching.'
        }, status=500)