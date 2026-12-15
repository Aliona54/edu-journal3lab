def menu(request):
    return {
        'menu': [
            {'url_name': 'home', 'title': 'Главная'},
            {'url_name': 'about', 'title': 'О системе'},
            {'url_name': 'contacts', 'title': 'Контакты'},
            {'url_name': 'attendance_list', 'title': 'Посещаемость'},
        ]
    }