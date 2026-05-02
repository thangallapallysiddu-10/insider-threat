from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from users.models import User_Registration

def adminlogin(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        if username == 'admin' and password == 'admin':
            request.session['is_admin'] = True
            return redirect('adminhome')
        else:
            messages.error(request, 'Invalid username or password.')
            return redirect('adminlogin')
    return render(request, 'adminlogin.html')

def adminhome(request):
    if not request.session.get('is_admin'):
        messages.error(request, 'Please login first.')
        return redirect('adminlogin')
    return render(request, 'admins/adminhome.html')

def adminlogout(request):
    request.session.flush()
    return redirect('home')

def view_users(request):
    if not request.session.get('is_admin'):
        return redirect('adminlogin')
    data = User_Registration.objects.all()
    return render(request, 'admins/view_users.html', {'data': data})

def activate_user(request, user_id):
    if not request.session.get('is_admin'):
        return redirect('adminlogin')
    user = get_object_or_404(User_Registration, id=user_id)
    user.status = 'active'
    user.save()
    return redirect('view_users')

def deactivate_user(request, user_id):
    if not request.session.get('is_admin'):
        return redirect('adminlogin')
    user = get_object_or_404(User_Registration, id=user_id)
    user.status = 'waiting'
    user.save()
    return redirect('view_users')