# ─────────────────────────────────────────────────────────────────────────────
# config.py  –  Edit this file to customise your categories before running
#               3_categorise.py and 4_writeback.py
# ─────────────────────────────────────────────────────────────────────────────

import os as _os
from dotenv import load_dotenv as _load
_load()

# Your Pixiv user ID — set PIXIV_USER_ID in .env
USER_ID = int(_os.environ["PIXIV_USER_ID"])

# Which bookmarks to fetch: "public", "private", or "both"
RESTRICT = "public"

# Seconds to sleep between API calls during harvest (keep >= 1.0 to avoid bans)
HARVEST_SLEEP = 1.5

# Seconds to sleep between write-back calls (keep >= 2.0 — this is the risky phase)
WRITEBACK_SLEEP = 2.0

# ─────────────────────────────────────────────────────────────────────────────
# CATEGORY RULES
# Keys   = the bookmark tag name that will appear in your Pixiv bookmarks
# Values = list of Pixiv artwork tags (Japanese or English) that trigger it
#
# Matching is case-insensitive for ASCII, exact for Japanese.
# A single work can match multiple categories (multi-label).
# NSFW is auto-detected from x_restrict field — no tag needed.
# ─────────────────────────────────────────────────────────────────────────────

CATEGORY_RULES = {

    "miku": [
        "初音ミク", "Hatsune Miku", "hatsune miku", "HatsuneMiku",
        "ミク", "Miku", "miku",
        "ミクさん", "初音みく", "初音ミクV3", "初音ミクNT", "初音未来",
        "Project DIVA", "プロジェクトDIVA",
        "MikuMikuDance", "MMD",
        "雪ミク", "雪ミク2017", "レーシングミク", "桜ミク", "あぴミク",
        "ニーゴミク", "ミクの日", "ラビットホール",
        "ミクさんマジ天使", "これはいい初音",
    ],

    "vocaloid": [
        "VOCALOID", "Vocaloid", "vocaloid",
        "ボーカロイド", "ボカロ",
        "鏡音リン", "鏡音レン", "鏡音リン・レン",
        "巡音ルカ", "MEIKO", "KAITO", "神威がくぽ", "氷山キヨテル",
        "IA", "flower", "flower(vocaloid)",
        "結月ゆかり", "CeVIO", "Synthesizer V", "SynthV",
        "可不", "KAFU", "星界", "裏命", "小春六花", "夏色花梨",
        "歌声合成", "音街ウナ", "v flower", "VY1", "VY2",
        "VOICEROID",
    ],

    "utau": [
        "UTAU", "utau",
        "重音テト", "波音リツ", "欲音ルコ", "デフォ子",
    ],

    "touhou": [
        "東方", "東方project", "東方Project", "東方プロジェクト",
        "博麗霊夢", "霧雨魔理沙", "フランドール・スカーレット",
        "レミリア・スカーレット", "十六夜咲夜", "魂魄妖夢",
        "西行寺幽々子", "八雲紫", "射命丸文", "古明地こいし",
        "古明地さとり", "東風谷早苗", "洩矢諏訪子", "八坂神奈子",
        "風見幽香", "チルノ", "アリス・マーガトロイド",
        "パチュリー・ノーレッジ", "紅魔郷", "妖々夢",
    ],

    "hololive": [
        "ホロライブ", "hololive", "Hololive", "ホロライブプロダクション",
        "HololiveEN", "ホロライブEN",
        "白上フブキ", "宝鐘マリン", "兎田ぺこら", "湊あくあ",
        "大空スバル", "百鬼あやめ", "戌神ころね", "猫又おかゆ",
        "星街すいせい", "ほしまちぎゃらりー",
        "夏色まつり", "赤井はあと", "白銀ノエル",
        "不知火フレア", "角巻わため", "常闇トワ", "桐生ココ",
        "獅白ぼたん", "雪花ラミィ", "尾丸ポルカ", "桃鈴ねね",
        "沙花叉クロヱ", "ラプラス・ダークネス", "鷹嶺ルイ",
        "博衣こより", "風真いろは",
        "さくらみこ", "潤羽るしあ",
        "Gawr Gura", "がうる・ぐら", "GawrGura",
        "Watson Amelia", "Mori Calliope", "Takanashi Kiara",
        "Ninomae Ina'nis", "Ninomae_Ina'nis",
        "IRyS", "IRySart",
        "Ceres Fauna", "Ouro Kronii", "Nanashi Mumei",
        "Hakos Baelz", "ハコス・ベールズ",
        "Shiori Novella", "Nerissa Ravencroft",
    ],

    "nijisanji": [
        "にじさんじ", "NIJISANJI", "Nijisanji",
        "月ノ美兎", "静凛", "葛葉", "叶", "本間ひまわり",
        "エクス・アルビオ", "加賀美ハヤト", "社築", "でびでび・でびる",
        "鈴原るる", "夢追翔", "にじさんじEN", "Luca Kaneshiro",
        "Shu Yamino", "Ike Eveland", "Vox Akuma", "Mysta Rias",
    ],

    "genshin": [
        "原神", "Genshin Impact", "genshin", "GenshinImpact",
        "蛍", "空", "パイモン", "胡桃", "甘雨", "神里綾華",
        "雷電将軍", "万葉", "フリーナ", "ナヴィア",
        "ファルザン", "Faruzan", "珐露珊",
        "シャルロット(原神)", "ナヒーダ",
    ],

    "blue-archive": [
        "ブルーアーカイブ", "Blue Archive", "blue archive", "BlueArchive",
        "ブルアカ",
        "天童アリス", "一伊那尓栖", "竜華キサキ",
        "キサキ(ブルーアーカイブ)", "ケイ(ブルーアーカイブ)", "空崎ヒナ", "古石ビジュー",
    ],

    "fate": [
        "Fate/GrandOrder", "FGO", "Fate", "Fate/stay night",
        "Fate/kaleid liner プリズマ☆イリヤ", "Fate/kaleidlinerプリズマ☆イリヤ",
        "プリズマ☆イリヤ",
        "イリヤスフィール・フォン・アインツベルン",
        "イリヤスフィール(プリズマ☆イリヤ)",
        "美遊・エーデルフェルト", "クロエ・フォン・アインツベルン",
        "遠坂凛", "アルトリア・ペンドラゴン", "マシュ・キリエライト",
    ],

    "honkai-star-rail": [
        "崩壊スターレイル", "崩坏星穹铁道", "崩壊:スターレイル",
        "HonkaiStarRail", "Honkai: Star Rail",
    ],

    "neptunia": [
        "超次元ゲイムネプテューヌ", "ネプテューヌシリーズ",
        "ユニ(ネプテューヌ)", "ネプテューヌ",
        "ブラックシスター", "ホワイトハート",
    ],

    "doa": [
        "DOA", "DOAX", "DOAXVV", "dead_or_alive", "Dead or Alive",
        "デッドオアアライブ",
        "マリー・ローズ", "marie_rose", "marie",
    ],

    "project-sekai": [
        "プロジェクトセカイ", "プロセカ", "ProjectSEKAI",
        "朝比奈まふゆ", "宵崎奏", "東雲絵名",
        "小豆沢こはね", "白石杏", "天馬咲希", "鳳えむ",
        "暁山瑞希", "喜多郁代", "三月なのか",
        "25時、ナイトコードで。",
    ],

    "vtuber": [
        "バーチャルYouTuber", "VTuber", "Vtuber",
        "キズナアイ",
    ],

    "anime": [
        "アニメ", "manga", "漫画",
        "呪術廻戦", "鬼滅の刃", "進撃の巨人", "チェンソーマン",
        "スパイファミリー", "ダンジョン飯", "葬送のフリーレン", "ユーベル(葬送のフリーレン)",
        "ウマ娘", "アズールレーン", "アズレン", "アズールレーン1000users入り",
        "ユニコーン(アズールレーン)", "綾波(アズールレーン)",
        "アークナイツ", "アークナイツ:エンドフィールド", "明日方舟", "明日方舟终末地", "ペリカ(エンドフィールド)",
        "かぐや様は告らせたい", "四宮かぐや", "藤原千花", "伊井野ミコ", "早坂愛",
        "フェアリーテイル", "FAIRYTAIL", "ウェンディ・マーベル",
        "艦これ", "艦隊これくしょん", "吹雪(艦隊これくしょん)",
        "ぼっち・ざ・ろっく!", "後藤ひとり", "山田リョウ(ぼっち・ざ・ろっく!)", "伊地知虹夏",
        "ガールズ&パンツァー", "ガルパン", "島田愛里寿",
        "League_of_Legends", "英雄联盟",
        "アイドルマスターシンデレラガールズ",
        "AngelBeats!", "立華奏", "立華かなで",
    ],

    "original": [
        "オリジナル", "original", "Original",
        "オリジナルキャラクター", "オリキャラ", "創作", "OC",
    ],

}

# Works with x_restrict == 1 (R-18) or 2 (R-18G) are auto-tagged "nsfw"
# regardless of CATEGORY_RULES above — no need to add anything here.
NSFW_TAG = "nsfw"
