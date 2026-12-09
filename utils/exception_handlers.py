from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from utils.exception import http_exception_handler, integrity_error_handler, sqlalchemy_error_handler, \
    general_exception_handler


def register_exception_handlers(app):
    """
    app.add_exception_handler(异常类型, 处理函数) --> 用来注册异常处理器
    注册全局异常处理：子类在前，父类在后；具体在前，抽象在后
        1. HTTPException：业务异常（具体）
        2. IntegrityError：数据库约束异常（具体）
        3. SQLAlchemyError：全部数据库异常（更宽泛）
        4. Exception：所有异常的兜底（最抽象）
    """
    app.add_exception_handler(HTTPException, http_exception_handler)  # 业务
    app.add_exception_handler(IntegrityError, integrity_error_handler)  # 数据完整性约束
    app.add_exception_handler(SQLAlchemyError, sqlalchemy_error_handler)  # 数据库
    app.add_exception_handler(Exception, general_exception_handler)  # 兜底
