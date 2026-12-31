"""Shared validation for subscription intake and local administration."""
import re

def validate_subscriber(email,name):
    if len(name)>120 or any(ord(c)<32 for c in name):raise ValueError('Некорректное имя.')
    pattern=r"[a-zA-Z0-9!#$%&'*+/=?^_`{|}~-]+(?:\.[a-zA-Z0-9!#$%&'*+/=?^_`{|}~-]+)*@(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\.)+[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?"
    if len(email)>254 or len(email.partition('@')[0])>64 or not re.fullmatch(pattern,email):raise ValueError('Введите корректный электронный адрес.')
