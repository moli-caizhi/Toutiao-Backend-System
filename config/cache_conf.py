import json
from typing import Any
import redis.asyncio as redis


REDIS_HOST = "localhost"
REDIS_PORT = 6379
REDIS_DB = 0


"""
1. 数据缓存:
     缓存是一种存储机制，用于临时存储数据或计算结果，当再次需要这些数据时，可以快速从缓存中检索，而不是重新
     进行耗时或昂贵的获取和计算过程。
     在网站开发中，缓存（Cache）是一个非常重要的概念，其核心作用是提高性能、降低延迟和减轻服务器负载。
     主要优势：
     1.提升性能和用户体验
     2.减轻服务器/数据库负载
     3.降低网络延迟
     4.节省资源和成本

2. Redis:
     Redis是一种高性能的Key-Value存储系统，它将数据存储在内存中，因此读写速度极快，非常适合作为应用层的缓存服务。
     在FastAPI这样的后端框架中，通常在应用层使用像Redis这样的内存数据存储作为缓存。
     步骤:
     1. 安装 Redis 的客户端
     2. 配置 Redis 客户端
     3. 封装缓存操作
     4. 设计缓存策略

3. 封装缓存操作:
     缓存操作就是围绕Redis做“存、取、删、判断、过期”等操作，让数据访问更快、数据库压力更小。
     Redis 基础 key-value 结构：value 只能存放字符串/字节，不能直接存 Python 字典、列表对象
     方法:
     1. setex(key: str, value: Any, expire: int) - 设置缓存并指定过期时间（秒）
     2. get(key: str) - 获取缓存值。若缓存不存在，返回 None
     3. delete(key: str) - 删除指定的缓存键
     4. exists(key: str) - 检查缓存键是否存在，返回布尔值
"""


# 创建 Redis 的连接对象
redis_client = redis.Redis(
    host=REDIS_HOST,  # Redis 服务器的主机地址
    port=REDIS_PORT,  # Redis 端口号
    db=REDIS_DB,  # Redis 数据库编号，0~15
    decode_responses=True  # 自动把字节数据解码为字符串返回
)


"""
缓存读取流程:
    1. 如果存入的是普通文字：使用 get_cache，直接取出原始字符串使用
    2. 如果存入的是经过 json.dumps 转换的 JSON 字符串：
        使用 get_json_cache，取出后用 json.loads() 反序列化为 Python 字典/列表
"""
# 读取缓存：直接返回取出的原始字符串（有可能是普通文本，也可能是 JSON 字符串）
async def get_cache(key: str):
    try:
        return await redis_client.get(key)
    except Exception as e:
        print(f"获取缓存失败：{e}")
        return None


# 读取：取出 JSON 格式字符串，反序列化为 Python 字典/列表
async def get_json_cache(key: str):
    try:
        data = await redis_client.get(key)
        if data:
            # JSON 字符串：'{"name":"张三"}'（文本）
            # Python 对象：{"name":"张三"}（字典，可以直接取键操作）
            # json.dumps()：Python 对象 → JSON 字符串（序列化）
            # json.loads()：JSON 字符串 → Python 对象(Python dict/list)（反序列化）
            return json.loads(data)  # 反序列化
        return None
    except Exception as e:
        print(f"获取 JSON 缓存失败：{e}")
        return None


"""
缓存存入流程:
    1. 如果是普通文字 → 直接作为字符串存入 Redis
    2. 如果是 Python 字典、列表 → 先用 json.dumps() 转为 JSON 字符串，再存入
    Redis 保存形式：key : 字符串
"""
# 设置缓存：缓存 setex(key, value, expire)
# expire 过期时间，单位秒
async def set_cache(key: str, value: Any, expire: int = 3600):
    try:
        # isinstance(value, (dict, list)): 判断 value 是不是字典或者列表
        # 第一个参数: 要判断的值
        # 第二个参数: 可以是一个类型，也可以放多个类型组成元组
        if isinstance(value, (dict, list)):
            # 序列化：Python 对象转为 JSON 字符串再存入
            value = json.dumps(value, ensure_ascii=False)  # 中文正常保存
        await redis_client.setex(key, expire, value)
        return True
    except Exception as e:
        print(f"设置缓存失败：{e}")
        return False
