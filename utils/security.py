from passlib.context import CryptContext

# 创建密码上下文
# bcrypt 是当前推荐的密码哈希算法，deprecated="auto" 表示自动处理旧算法
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


# 密码加密
def get_hash_password(password: str):
    # 把明文密码转成哈希值，用于存库
    return pwd_context.hash(password)


# 密码验证: verify 返回值是布尔型
# plain_password: 明文密码
# hashed_password: 哈希值(密文密码)
def verify_password(plain_password, hashed_password):
    # 验证密码是否正确
    return pwd_context.verify(plain_password, hashed_password)