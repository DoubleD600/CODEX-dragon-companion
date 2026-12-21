"""Short, local suggestions. Never retain a draft or call the chat transport."""

# One suggestion per interaction. Do not mine chat history, clipboard or project text.
BY_EVENT = {
    "angling": "钓到什么啦？", "catch": "给小鱼起个名字吧。", "sock": "那另一只袜子呢？",
    "airmail": "信里写了什么呀？", "mail": "我也给你写封信。", "soap": "泡泡里藏着什么？",
    "pop": "再吹一个大的！", "sneeze": "给你一张小纸巾。", "tea": "一起喝杯茶吧。",
    "hot": "好啦，给你递冰袋。", "huff": "好啦，摸摸头。", "cool": "现在凉快点了吗？",
    "caught": "偷看什么呢？", "caught_nap": "要不要再睡一会？", "nap": "做了什么梦？",
    "pat": "还想再摸摸吗？", "pet": "还想再摸摸吗？", "wing": "带我兜一圈吧。",
    "snack": "你最喜欢什么口味？", "share": "这口留给小泡。", "cloud": "小泡在想什么？",
    "done": "一起庆祝一下吧！", "proud": "想要什么奖励？", "think": "在想什么呢？",
    "break": "一起伸个懒腰吧。", "morning": "早呀，睡得好吗？", "night": "给我讲个睡前故事吧。",
}
TOPICS = (("袜子", "sock"), ("纸飞机", "airmail"), ("钓鱼", "angling"), ("泡泡", "soap"),
          ("小泡", "cloud"), ("冰袋", "cool"), ("马卡龙", "snack"), ("做梦", "nap"))
PHRASES = (
    "你好呀！", "你叫什么名字？", "你今天开心吗？", "你在想什么？", "你想吃什么呀？",
    "你能陪我聊会儿吗？", "你最喜欢什么？", "你觉得呢？", "你还记得我吗？", "你会讲故事吗？",
    "我想听个故事。", "我有点累了。", "我今天有点累。", "我好困呀。", "我回来啦！",
    "今天过得怎么样？", "今天辛苦啦。", "今天有点累。", "今天有什么趣事？", "今天心情好吗？",
    "陪我聊会儿吧。", "陪我休息一下吧。", "给我讲个笑话吧。", "给我一点鼓励吧。",
    "讲个故事吧。", "讲个笑话吧。", "说说你的宝藏吧。", "说个冷笑话吧。", "说点有趣的吧。",
    "再讲一个吧！", "再来一次！", "然后呢？", "接着说吧。", "为什么呀？", "真的吗？",
    "好呀！", "好可爱！", "好了，摸摸头。", "抱抱你。", "摸摸头。", "夸夸我吧！",
    "早上好！", "中午好！", "晚上好！", "晚安，做个好梦。", "明天见！", "谢谢你！",
    "加油呀！", "一起休息一下吧。", "小泡去哪了？", "帮我想个名字吧。", "在干什么呢？",
    "在忙什么呢？", "有什么好玩的？", "有点不开心。", "怎么啦？", "那另一只袜子呢？",
    "Hello!", "How are you?", "Tell me a story.", "Good morning!", "Good night!", "Thank you!",
)


def suggestion(prefix, name, scene="", line=""):
    """Only propose a suffix, leaving input before the caret byte-for-byte intact."""
    if len(prefix) > 60 or "\n" in prefix:
        return ""
    favorite = BY_EVENT.get(scene)
    if not favorite:
        favorite = next((BY_EVENT[k] for word, k in TOPICS if word in line), "")
    greeting = name + "，在吗？" if len(name) <= 7 else "在吗？"
    if not prefix:
        return favorite or greeting
    named = (name + "，在吗？", name + "，早呀！", name + "，晚安。", name + "，抱抱！")
    options = (favorite, *named, *PHRASES, *BY_EVENT.values())
    for value in options:
        if len(value) > len(prefix) and value[:len(prefix)].lower() == prefix.lower():
            return value[len(prefix):]
    return ""
