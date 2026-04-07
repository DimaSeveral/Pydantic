from pydantic import BaseModel, field_validator, Field
import re
from typing import Optional
from email_validator import validate_email, EmailNotValidError


class feedback(BaseModel):
    name: str = Field(min_length = 2, max_length = 50)
    message: str = Field(min_length = 10, max_length = 500)

    @field_validator('message')
    def validate_message(cls, message):
        bad_words = ["редиска", "бяка", "козявка"]
        pattern = r'\b(?:' + '|'.join(w[:-1] for w in bad_words) +'(а|и|е|у|ой|ою)'+ r')\w*\b'

        if re.search(pattern, message, re.IGNORECASE):
            raise ValueError('Использование недопустимых слов')
        return message
    
class Contact(BaseModel):
    email: str = Field(description="Email")
    phone: Optional[str] = Field(None, description="Telephone")
    
    @field_validator('email')
    def validate_email(cls, email):
        try:
            valid = validate_email(email)
            return valid.normalized
        except EmailNotValidError as e:
            raise ValueError(f"Некорректный формат email:{str(e)}")
    
    @field_validator('phone')
    def validate_phone(cls, phone):
        if phone is None:
            return phone
        phone_digits = re.sub(r"\D", "", phone)

        if len(phone_digits) < 7 or len(phone_digits) > 15:
            raise ValueError("Телефон должнен быть от 7 до 15 цифр")
        return phone_digits