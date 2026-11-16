#!/usr/bin/env python3
"""User-operated SMTP setup; never print credentials or place them in dist."""
import getpass,json,os,smtplib,ssl,tempfile
from pathlib import Path

def main():
    root=Path(__file__).resolve().parents[1]
    target=root/'private'/'smtp.json'
    print('Подключение почты noreply@dalekozashli.ru')
    print('Пароль будет передан только SMTP-серверу Majordomo по защищённому соединению.')
    print('Он сохранится в закрытой папке проекта, вне файлов сайта. Ввод не отображается.\n')
    for attempt in range(3):
        password=getpass.getpass('Введите пароль ящика и только затем нажмите Enter: ')
        if not password:
            print('Пароль не введён. Попробуйте ещё раз. Символы при вводе не видны.')
            continue
        print('Проверяем подключение…')
        try:
            with smtplib.SMTP_SSL('smtp.majordomo.ru',465,timeout=20,context=ssl.create_default_context()) as smtp:
                smtp.login('noreply@dalekozashli.ru',password)
            break
        except smtplib.SMTPAuthenticationError:
            print('Majordomo не принял пароль. Введите пароль именно от noreply@dalekozashli.ru, не от панели хостинга.')
        except Exception:
            print('Не удалось подключиться к Majordomo. Настройки не сохранены.');return
    else:
        print('Три попытки завершены. Настройки не сохранены. Проверьте пароль ящика в Majordomo.');return
    target.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    fd,temp=tempfile.mkstemp(prefix='.smtp-',dir=target.parent)
    try:
        os.fchmod(fd,0o600)
        with os.fdopen(fd,'w') as out:
            json.dump({'host':'smtp.majordomo.ru','port':465,'username':'noreply@dalekozashli.ru','from':'noreply@dalekozashli.ru','password':password},out)
        os.replace(temp,target)
    finally:
        if os.path.exists(temp):os.unlink(temp)
    print('\nПодключение проверено. Закрытые настройки сохранены. Можно написать «готово» в чате.')

if __name__=='__main__':
    main()
