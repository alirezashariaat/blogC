from django.core.mail.backends.console import EmailBackend
import base64


class ReadableConsoleEmailBackend(EmailBackend):

    def write_message(self, message):
        print('\n' + '=' * 70)
        print('Subject:', message.subject)
        print('From:', message.from_email)
        print('To:', ', '.join(message.to))

        for part in message.message().walk():
            content_type = part.get_content_type()

            if content_type in ('text/plain', 'text/html'):
                payload = part.get_payload(decode=True)

                if payload:
                    charset = part.get_content_charset() or 'utf-8'
                    print('\n---', content_type, '---')
                    print(payload.decode(charset, errors='replace'))

        print('=' * 70 + '\n')
