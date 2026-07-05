from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),

    # AUTHORITY
    path('authority/signup/',          views.authority_signup,    name='authority_signup'),
    path('authority/login/',           views.authority_login,     name='authority_login'),
    path('authority/forgot/',          views.authority_forgot,    name='authority_forgot'),
    path('authority/verify-otp/',      views.authority_verify_otp,name='authority_verify_otp'),
    path('authority/reset-password/',  views.authority_reset_pw,  name='authority_reset_pw'),
    path('authority/dashboard/',       views.authority_dashboard, name='authority_dashboard'),
    path('authority/upload/',          views.upload_certificate,  name='upload_certificate'),
    path('authority/success/',         views.upload_success,      name='upload_success'),
    path('authority/certs/',           views.view_certificates,   name='view_certificates'),
    path('authority/certs/delete/<int:cert_id>/', views.delete_certificate, name='delete_certificate'),
    path('authority/logout/',          views.authority_logout,    name='authority_logout'),

    # COMPANY
    path('company/signup/',            views.company_signup,           name='company_signup'),
    path('company/login/',             views.company_login,            name='company_login'),
    path('company/forgot/',            views.company_forgot,           name='company_forgot'),
    path('company/verify-otp/',        views.company_verify_otp,       name='company_verify_otp'),
    path('company/reset-password/',    views.company_reset_pw,         name='company_reset_pw'),
    path('company/dashboard/',         views.company_dashboard,        name='company_dashboard'),
    path('company/request/',           views.send_request,             name='send_request'),
    path('company/verify/',            views.authenticate_certificate, name='authenticate_certificate'),
    path('company/history/',           views.verification_history,     name='verification_history'),
    path('company/logout/',            views.company_logout,           name='company_logout'),

    # STUDENT
    path('student/signup/',            views.student_signup,    name='student_signup'),
    path('student/login/',             views.student_login,     name='student_login'),
    path('student/forgot/',            views.student_forgot,    name='student_forgot'),
    path('student/verify-otp/',        views.student_verify_otp,name='student_verify_otp'),
    path('student/reset-password/',    views.student_reset_pw,  name='student_reset_pw'),
    path('student/dashboard/',         views.student_dashboard, name='student_dashboard'),
    path('student/logout/',            views.student_logout,    name='student_logout'),

    # PUBLIC
    path('verify/',                    views.public_verify,  name='public_verify'),
    path('cert/<int:cert_id>/',        views.cert_detail,    name='cert_detail'),
]
