# Mapped --> 类型注解
# mapped_column --> 映射字段
from typing import Optional

from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from datetime import datetime
from sqlalchemy import DateTime, Integer, String, Index, Text, ForeignKey

"""
    1.传函数本身（不带括号）→ 每次 INSERT 时 SQLAlchemy 帮你调用一次，
    所以每行拿到的是当时的真实时间
    2. 传函数调用结果（带括号）→ 括号在 Python 加载这个模型文件时就已经执行完了，
    计算出一个固定时间，之后所有插入都用这个死值
"""
    # ================= 三种时间默认值写法对比 =================
    # 1. default=func.now()        --> 推荐
    #    生成的 SQL：INSERT INTO book (...) VALUES (..., NOW())
    #    谁算的：数据库服务器
    #    何时算：每条 INSERT 时
    #    每行不同：是
    #    缺点：只精确到秒；受 MySQL 时区影响；手动执行 SQL 插入时仍为空
    #
    # 2. default=datetime.now      --> 推荐
    #    生成的 SQL：INSERT INTO book (...) VALUES (..., '2026-12-08 16:10:23.451')
    #    谁算的：运行 Python 的机器
    #    何时算：每条 INSERT 时
    #    每行不同：是
    #    优点：精确到微秒；不依赖数据库时区设置
    #
    # 3. default=datetime.now()    --> 不推荐
    #    生成的 SQL：INSERT INTO book (...) VALUES (..., '2026-12-08 16:00:00.000')
    #    谁算的：Python
    #    何时算：模型文件被 import 的那一刻，仅一次
    #    每行不同：否！所有行都是同一个值
    #
    # ---- 实际表现（假设 12-08 16:00 启动服务）----
    #   插入时刻         1. func.now()          2. datetime.now           3. datetime.now()
    #   16:10 第 1 条    2026-12-08 16:10:23  2026-12-08 16:10:23.451 2026-12-08 16:00:00.000
    #   16:30 第 2 条    2026-12-08 16:30:11  2026-12-08 16:30:11.112 2026-12-08 16:00:00.000
    #   次日 09:00       2026-12-09 09:00:05  2026-12-09 09:00:05.318 2026-12-08 16:00:00.000
    #                    ↑跟着真实时间走         ↑跟着真实时间走          ↑永远停在启动那一刻
    #
    # ---- 排查口诀 ----
    #   所有行时间完全一样且等于启动时间 → 3. default=datetime.now() 多写了括号
    #   时间统一慢 8 小时               → 1. default=func.now() MySQL 时区被设成了 UTC
    #   同一秒插两条时间相同             → 正常现象，1. default=func.now() 只到秒
    #
    # ---- 想让手动 SQL 插入也有值 ----
    #   用 server_default=func.now()，会写进建表语句 DEFAULT CURRENT_TIMESTAMP
    # ========================================================



class Base(DeclarativeBase):
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.now, # default=datetime.now 记录的是插入那一刻的时间
                              # default=datetime.now()记录的是程序启动那一刻的时间。
        comment="创建时间"
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.now,
        onupdate=datetime.now, # onupdate=datetime.now 记录的是更新那一刻的时间
        comment="更新时间"
    )


# 继承 Base --> 这是一个映射到数据库表的模型
class Category(Base):
    __tablename__ = "news_category"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
        comment="分类ID"
    )
    name: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        nullable=False,
        comment="分类名称"
    )
    sort_order: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
        comment="排序"
    )

    def __repr__(self):
        # 决定对象被 print 出来时的样子，只影响调试显示，不影响数据
        # 不写： <__main__.Category object at 0x000001F4A2B3C8D0> 看不出是哪条数据
        # 写了： <Category(id=1, name=技术, sort_order=0)>
        # print(obj)、repr(obj)、打印列表时都会自动调用
        # 注意：不要把关联对象（如 self.articles）写进来，异步环境下会触发懒加载报错
        return f"<Category(id={self.id}, name={self.name}, sort_order={self.sort_order})>"


class News(Base):
    __tablename__ = "news"

    # 创建索引：提升查询速度 → 添加目录
    # fk_news_category_idx: 索引名
    # category_id: 创建索引的字段名
    __table_args__ = (
        Index('fk_news_category_idx', 'category_id'),  # 高频查询场景
        Index('idx_publish_time', 'publish_time')  # 按发布时间排序
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True, comment="新闻ID")
    title: Mapped[str] = mapped_column(String(255), nullable=False, comment="新闻标题")
    description: Mapped[Optional[str]] = mapped_column(String(500), comment="新闻简介")
    content: Mapped[str] = mapped_column(Text, nullable=False, comment="新闻内容")
    image: Mapped[Optional[str]] = mapped_column(String(255), comment="封面图片URL")
    author: Mapped[Optional[str]] = mapped_column(String(50), comment="作者")
    category_id: Mapped[int] = mapped_column(Integer, ForeignKey('news_category.id'), nullable=False, comment="分类ID")
    views: Mapped[int] = mapped_column(Integer, default=0, nullable=False, comment="浏览量")
    publish_time: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, comment="发布时间")

    def __repr__(self):
        return f"<News(id={self.id}, title='{self.title}', views={self.views})>"