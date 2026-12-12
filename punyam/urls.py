from django.contrib import admin
from django.urls import path, include
from api.views import admin_page,astrologer_page,login_page


urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('api.urls')),
    path('admin-page/', admin_page, name='admin_page'),
        path('astrologer-page/', astrologer_page, name='astrologer_page'),
            path('login/', login_page, name='login_page'),


]
