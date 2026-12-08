class DomainError(Exception):
    """Business rule violation; `code` is stable for clients, `message` is shown to people."""

    code = "domain_error"
    message = "Операция недоступна"

    def __init__(self, message: str | None = None) -> None:
        super().__init__(message or self.message)
        if message:
            self.message = message


class NotFoundError(DomainError):
    code = "not_found"
    message = "Не найдено"


class ForbiddenError(DomainError):
    code = "forbidden"
    message = "Недостаточно прав"


class NotAuthenticatedError(DomainError):
    code = "not_authenticated"
    message = "Нужно войти"


class SlotTakenError(DomainError):
    code = "slot_taken"
    message = "Это время уже заняли. Выберите другое."


class NoFreeBarberError(DomainError):
    code = "no_free_barber"
    message = "На это время все мастера заняты"


class OutsideScheduleError(DomainError):
    code = "outside_schedule"
    message = "Мастер в это время не работает"


class TooLateError(DomainError):
    code = "too_late"
    message = "На это время записаться уже нельзя"


class ChangeWindowClosedError(DomainError):
    code = "change_window_closed"
    message = "Отменить или перенести запись можно не позже чем за 2 часа"


class InvalidTransitionError(DomainError):
    code = "invalid_transition"
    message = "Нельзя изменить статус этой записи"


class InvalidPhoneError(DomainError):
    code = "invalid_phone"
    message = "Нужен российский номер: +7 и 10 цифр"


class WrongCodeError(DomainError):
    code = "wrong_code"
    message = "Неверный код"


class CodeExpiredError(DomainError):
    code = "code_expired"
    message = "Код устарел, запросите новый"


class TooManyRequestsError(DomainError):
    code = "too_many_requests"
    message = "Слишком много попыток, попробуйте позже"


class BadCredentialsError(DomainError):
    code = "bad_credentials"
    message = "Неверный логин или пароль"


class InvalidScheduleError(DomainError):
    code = "invalid_schedule"
    message = "Расписание заполнено неверно"
