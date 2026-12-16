# اصلاح شد: قبلاً messages به اشتباه از django.core.checks ایمپورت می‌شد و messages.success خطای AttributeError می‌داد
from django.contrib import messages
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required

from ticket.models import Ticket

from .forms import TicketForm


# def ticket(request):
#     if request.method == 'POST':
#         form = TicketForm(request.POST)
#         if form.is_valid():
#             form.save()
#             return redirect('ticket:ticket')
#     else:
#         form = TicketForm()
#     return render(request, 'forms/ticket.html', {'form': form})


def ticket(request):
    if request.method == 'POST':
        form = TicketForm(request.POST)
        if form.is_valid():
            ticket_obj = form.save(commit=False)
            if request.user.is_authenticated:
                ticket_obj.user = request.user
            ticket_obj.save()

            messages.success(
                request, 'تیکت شما با موفقیت ثبت شد. کارشناسان ما در اسرع وقت پاسخ خواهند داد.')
            return redirect('ticket:ticket')
        else:
            messages.error(
                request, 'لطفاً خطاهای مشخص‌شده در فرم را اصلاح کنید.')
    else:
        initial_data = {}
        if request.user.is_authenticated:
            initial_data = {
                'first_name': request.user.first_name,
                'last_name': request.user.last_name,
                'email': request.user.email,
            }
            if hasattr(request.user, 'account'):
                phone = getattr(request.user.account, 'phone', '')
                if phone:
                    initial_data['phone'] = phone

        form = TicketForm(initial=initial_data)

    return render(request, 'forms/ticket.html', {'form': form})


# اصلاح شد: این ویو قبلاً به خاطر نبودن فیلد user در مدل Ticket خطای FieldError می‌داد؛ حالا فیلد user اضافه شده و آدرسش در urls.py ثبت شده است
@login_required
def my_tickets(request):
    tickets = Ticket.objects.filter(user=request.user)
    return render(request, 'forms/my_tickets.html', {'tickets': tickets})
