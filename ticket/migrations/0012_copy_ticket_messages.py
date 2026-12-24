from django.db import migrations


def copy_messages(apps, schema_editor):
    # دریافت مدل‌ها در نسخه فعلی مایگریشن
    Ticket = apps.get_model('ticket', 'Ticket')
    TicketMessage = apps.get_model('ticket', 'TicketMessage')

    db = schema_editor.connection.alias
    messages = TicketMessage.objects.using(db)

    for ticket in Ticket.objects.using(db).iterator():

        # انتقال پیام اولیه کاربر
        if ticket.message and ticket.message.strip():
            messages.get_or_create(
                ticket_id=ticket.pk,
                sender_type='USR',
                message=ticket.message,
                created_at=ticket.created_at,
                defaults={'sender_id': ticket.user_id}
            )

        # انتقال پاسخ قدیمی پشتیبانی
        if ticket.response and ticket.response.strip():
            messages.get_or_create(
                ticket_id=ticket.pk,
                sender_type='SUP',
                message=ticket.response,
                created_at=ticket.updated_at,
                defaults={'sender_id': None}
            )


class Migration(migrations.Migration):

    dependencies = [
        ('ticket', '0011_alter_ticket_status'),
    ]

    operations = [
        migrations.RunPython(
            copy_messages,
            migrations.RunPython.noop
        ),
    ]
