from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field, field_validator
from email_validator import validate_email, EmailNotValidError
import re
from typing import List, Optional

app = FastAPI()

feedbacks = []

class Contact(BaseModel):
    email: str = Field(..., description="Email пользователя")
    phone: Optional[str] = Field(None, description="Телефон пользователя (только цифры, 7-15 символов)")
    
    @field_validator('email')
    def validate_email(cls, email):
        """Валидация формата email с помощью библиотеки email_validator"""
        try:
            # Валидируем email
            valid = validate_email(email)
            # Возвращаем нормализованный email (обычно в нижнем регистре)
            return valid.normalized
        except EmailNotValidError as e:
            raise ValueError(f'Некорректный формат email: {str(e)}')
    
    @field_validator('phone')
    def validate_phone(cls, phone):
        """Валидация телефона: только цифры, длина 7-15 символов"""
        if phone is None:
            return phone
        
        # Удаляем всё, кроме цифр
        phone_digits = re.sub(r'\D', '', phone)
        
        # Проверяем длину
        if len(phone_digits) < 7 or len(phone_digits) > 15:
            raise ValueError('Телефон должен содержать от 7 до 15 цифр')
        
        # Возвращаем только цифры
        return phone_digits


class Feedback(BaseModel):
    name: str = Field(min_length=2, max_length=50, description="Имя пользователя")
    message: str = Field(min_length=10, max_length=500, description="Текст отзыва")
    contact: Contact = Field(..., description="Контактная информация пользователя")
    
    @field_validator('message')
    def validate_message(cls, message):
        """Валидация сообщения на наличие запрещённых слов"""
        bad_words = ["редиска", "бяка", "козявка"]
        pattern = r'\b(?:' + '|'.join(w[:-1] for w in bad_words) + '(а|и|е|у|ой|ою)' + r')\w*\b'
        
        if re.search(pattern, message, re.IGNORECASE):
            raise ValueError('Использование недопустимых слов')
        return message


# GET запрос на все отзывы (с фильтрацией по is_premium)
@app.get("/feedbacks", response_model=List[Feedback])
async def get_all_feedbacks(
    is_premium: Optional[bool] = Query(
        None, 
        description="Фильтр по премиум-статусу (true - только премиум, false - только обычные, None - все)"
    )
):

    if is_premium is None:
        return feedbacks
    
    # Фильтруем отзывы по параметру is_premium
    filtered_feedbacks = [fb for fb in feedbacks if fb.get('is_premium') == is_premium]
    
    return filtered_feedbacks

# POST запрос на создание отзыва
@app.post("/feedback")
async def create_feedback(
    feedback: Feedback,
    is_premium: Optional[bool] = Query(
        False, 
        description="Премиум-статус пользователя (по умолчанию False)"
    )
):

    # Преобразуем отзыв в словарь и добавляем премиум-статус
    feedback_dict = feedback.dict()
    feedback_dict['is_premium'] = is_premium
    
    # Сохраняем отзыв в список
    feedbacks.append(feedback_dict)
    
    return {
        "message": f"Спасибо, {feedback.name}! Ваш отзыв сохранён.",
        "is_premium": is_premium,
        "contact_info": {
            "email": feedback.contact.email,
            "phone": feedback.contact.phone
        }
    }

# GET запрос для получения одного отзыва по индексу
@app.get("/feedback/{index}")
async def get_feedback_by_index(index: int):
    """Возвращает отзыв по его индексу в списке"""
    if index < 0 or index >= len(feedbacks):
        raise HTTPException(status_code=404, detail="Отзыв не найден")
    return feedbacks[index]

# GET запрос на корневой маршрут
@app.get("/")
async def root():
    return {
        "message": "API отзывов работает",
        "endpoints": {
            "GET /feedbacks": "Получить все отзывы (параметр is_premium: true/false)",
            "POST /feedback": "Добавить новый отзыв (параметр is_premium: true/false)",
            "GET /feedback/{index}": "Получить отзыв по индексу"
        },
        "example_request": {
            "method": "POST",
            "url": "/feedback?is_premium=true",
            "body": {
                "name": "Анна",
                "message": "Отличный магазин!",
                "contact": {
                    "email": "anna@example.com",
                    "phone": "79123456789"
                }
            }
        }
    }
#http GET http://127.0.0.1:8000/feedback/0
#http POST http://127.0.0.1:8000/feedback?is_premium=true \ name="Анна" \ message="Отличный магазин!" \ contact:='{"email": "anna@example.com", "phone": "79123456789"}'
#http GET http://127.0.0.1:8000/feedbacks