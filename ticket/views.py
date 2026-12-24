# اصلاح شد: قبلاً messages به اشتباه از django.core.checks ایمپورت می‌شد و messages.success خطای AttributeError می‌داد
from django.contrib import messages
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, permission_required
from django.db import transaction
from django.views.decorators.http import require_http_methods, require_POST
from django.core.paginator import Paginator
from django.db.models import Count
from django.http import JsonResponse
from django.template.loader import render_to_string
from django.views.decorators.cache import never_cache


from ticket.models import Ticket, TicketMessage

from .forms import TicketForm, TicketMessageForm


def ticket(request):
    if request.method == 'POST':
        form = TicketForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                ticket_obj = form.save(commit=False)
                if request.user.is_authenticated:
                    ticket_obj.user = request.user
                ticket_obj.save()
                TicketMessage.objects.create(ticket=ticket_obj, sender=ticket_obj.user, sender_type=TicketMessage.SenderType.USER,
                                             message=form.cleaned_data['message'], created_at=ticket_obj.created_at)
            messages.success(
                request, 'تیکت شما با موفقیت ثبت شد. کارشناسان ما در اسرع وقت پاسخ خواهند داد.')
            if request.user.is_authenticated:
                return redirect('ticket:ticket_detail', pk=ticket_obj.pk)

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
    tickets = Ticket.objects.filter(
        user=request.user
    ).annotate(
        message_count=Count('messages')
    ).order_by('-updated_at', '-id')
    paginator = Paginator(tickets, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    return render(request, 'forms/my_tickets.html', {'tickets': page_obj})


def get_accessible_tickets(user):
    if user.has_perm('ticket.change_ticket'):
        return Ticket.objects.all()
    return Ticket.objects.filter(user=user)


def chat_response(request, ticket, *, conflict=False):
    # در صورت تغییر گفتگو، فقط HTML پیام‌ها را به مرورگر برمی‌گردانیم.
    version = ticket.updated_at.isoformat()
    data = {
        'version': version,
        'status': ticket.status,
        'status_display': ticket.get_status_display(),
        'closed': ticket.status == Ticket.Status.CLOSED,
    }
    if request.method == 'POST' or request.GET.get('version') != version:
        data['html'] = render_to_string('forms/partials/ticket_messages.html', {
            'ticket': ticket,
            'ticket_messages': ticket.messages.select_related('sender__account'),
        }, request=request)
    return JsonResponse(data, status=409 if conflict else 200)


@never_cache
@login_required
@require_http_methods(['GET', 'POST'])
def ticket_detail(request, pk):
    ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'
    tickets = get_accessible_tickets(request.user)

    ticket_obj = get_object_or_404(tickets, pk=pk)
    if ajax and request.method == 'GET':
        return chat_response(request, ticket_obj)
    is_support = (request.user.has_perm('ticket.change_ticket')
                  and ticket_obj.user_id != request.user.pk)
    if request.method == 'POST':
        form = TicketMessageForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                ticket_obj = get_object_or_404(
                    tickets.select_for_update(), pk=pk)
                if ticket_obj.status == Ticket.Status.CLOSED:
                    if ajax:
                        return chat_response(request, ticket_obj, conflict=True)
                    messages.error(request, 'این تیکت بسته شده است')
                    return redirect('ticket:ticket_detail', pk=pk)
                message = form.save(commit=False)
                message.ticket = ticket_obj
                message.sender = request.user
                if is_support:
                    message.sender_type = TicketMessage.SenderType.SUPPORT
                    ticket_obj.status = Ticket.Status.RESPONDED
                else:
                    message.sender_type = TicketMessage.SenderType.USER
                    ticket_obj.status = Ticket.Status.UNRESPONDED
                message.save()
                ticket_obj.save(
                    update_fields=['status', 'updated_at']
                )

            if ajax:
                return chat_response(request, ticket_obj)
            return redirect('ticket:ticket_detail', pk=pk)
        if ajax:
            return JsonResponse({'errors': form.errors}, status=400)

    else:
        form = TicketMessageForm()

    # دریافت تمام پیام‌های مکالمه
    ticket_messages = ticket_obj.messages.select_related(
        'sender', 'sender__account')

    context = {
        'ticket': ticket_obj,
        'ticket_messages': ticket_messages,
        'form': form,
        'is_support': is_support,
    }

    return render(request, 'forms/ticket_detail.html', context)


@login_required
@require_POST
def close_ticket(request, pk):
    ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'
    tickets = get_accessible_tickets(request.user)
    with transaction.atomic():
        ticket_obj = get_object_or_404(tickets.select_for_update(), pk=pk)
        if ticket_obj.status != Ticket.Status.CLOSED:
            ticket_obj.status = Ticket.Status.CLOSED

            ticket_obj.save(
                update_fields=['status', 'updated_at']
            )

            if not ajax:
                messages.success(request, 'تیکت با موفقیت بسته شد.')

    if ajax:
        return chat_response(request, ticket_obj)
    return redirect('ticket:ticket_detail', pk=pk)


@login_required
@permission_required('ticket.change_ticket', raise_exception=True)
def support_tickets(request):

    # دریافت تمام تیکت‌ها به همراه اطلاعات کاربر
    tickets = Ticket.objects.select_related(
        'user', 'user__account'
    )

    # دریافت وضعیت انتخاب‌شده از آدرس
    status = request.GET.get('status')

    # فیلتر کردن براساس وضعیت معتبر
    if status in Ticket.Status.values:
        tickets = tickets.filter(status=status)

    # محاسبه تعداد پیام‌های هر تیکت
    tickets = tickets.annotate(
        message_count=Count('messages')
    ).order_by('-updated_at', '-id')

    # صفحه‌بندی تیکت‌ها
    paginator = Paginator(tickets, 15)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'tickets': page_obj,
        'statuses': Ticket.Status.choices,
        'selected_status': status,
    }

    return render(request, 'forms/support_tickets.html', context)
