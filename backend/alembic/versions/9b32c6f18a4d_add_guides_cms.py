"""add guide CMS and migrate the five public guide topics

Revision ID: 9b32c6f18a4d
Revises: f07a7c47cc83
"""
from collections.abc import Sequence
import json
from pathlib import Path
import uuid

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from alembic import op

revision: str = "9b32c6f18a4d"
down_revision: str | None = "f07a7c47cc83"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


PHOTO = "https://images.unsplash.com/{photo}?auto=format&fit=crop&w=1400&q=85"
PHOTO_SOURCES = {
    "photo-1664293282001-0363011a3cc9": "https://unsplash.com/photos/a-woman-with-curly-hair-GYg6t9rztC4",
    "photo-1515232009885-bffa6149eb02": "https://unsplash.com/photos/grayscale-photo-of-curly-hair-wig-pomNU2mFtC8",
    "photo-1634746715098-6cafbc6a7a00": "https://unsplash.com/photos/a-woman-with-long-curly-hair-standing-in-the-street-EuzwQ8sIpNY",
    "photo-1680670500665-22e480bcb0fa": "https://commons.wikimedia.org/wiki/File:Brushing_and_Detangling_Long_Hair_-_50901903096.jpg",
}
PHOTO_URLS = {
    "photo-1680670500665-22e480bcb0fa": "https://upload.wikimedia.org/wikipedia/commons/1/12/Brushing_and_Detangling_Long_Hair_-_50901903096.jpg",
}


def _translation(title, summary, quick_title, quick_answer, section_title, body, points, photo, alt):
    return {
        "title": title,
        "summary": summary,
        "quick_title": quick_title,
        "quick_answer": quick_answer,
        "read_time": "5 min",
        "note": None,
        "hero_image": {
            "url": PHOTO_URLS.get(photo, PHOTO.format(photo=photo)),
            "alt_text": alt,
            "caption": "",
            "source_url": PHOTO_SOURCES[photo],
            "license": "CC BY 2.0" if photo in PHOTO_URLS else "Unsplash License",
            "credit": "Gee Hair" if photo in PHOTO_URLS else "",
        },
        "sections": [{"title": section_title, "body": body, "points": points, "media": []}],
        "videos": [],
    }


GUIDES = [
    ("choose", "CHOOSING", {
        "en": _translation("Choose a look that fits your routine", "Compare the style, fit and care routine you want before choosing a wig or extensions.", "Start with your everyday life", "Think about how often you will wear the style, the finish you want and how much time you can give to care. Compare the exact item details before ordering.", "Compare the look and the upkeep", "Save a reference photo and use it to compare texture, length, color and parting with the exact product listing.", ["Check whether the item is a wig, bundle, closure or frontal.", "Confirm what is included, how it is installed and the product's care instructions."], "photo-1664293282001-0363011a3cc9", "A woman with defined curly hair, showing one possible finished look."),
        "fr": _translation("Choisissez un style adapté à votre routine", "Comparez le style, la tenue et l’entretien souhaités avant de choisir une perruque ou des extensions.", "Commencez par votre quotidien", "Pensez à la fréquence de port, au résultat souhaité et au temps disponible pour l’entretien. Comparez les détails exacts du produit avant de commander.", "Comparez le style et l’entretien", "Gardez une photo de référence et comparez la texture, la longueur, la couleur et la raie avec la fiche du produit.", ["Vérifiez s’il s’agit d’une perruque, de mèches, d’une closure ou d’une frontal.", "Confirmez le contenu, la pose et les consignes d’entretien."], "photo-1664293282001-0363011a3cc9", "Une femme aux cheveux bouclés, illustrant un style final possible."),
        "vi": _translation("Chọn kiểu tóc phù hợp với thói quen của bạn", "So sánh kiểu dáng, độ vừa vặn và cách chăm sóc trước khi chọn tóc giả hoặc tóc nối.", "Bắt đầu từ sinh hoạt hằng ngày", "Hãy nghĩ về tần suất sử dụng, kiểu tóc mong muốn và thời gian bạn có thể dành cho việc chăm sóc. So sánh thông tin chính xác của sản phẩm trước khi đặt hàng.", "So sánh kiểu tóc và cách chăm sóc", "Lưu ảnh tham khảo và so sánh kết cấu, độ dài, màu sắc cùng ngôi tóc với trang sản phẩm cụ thể.", ["Kiểm tra sản phẩm là tóc giả, tóc bó, closure hay frontal.", "Xác nhận thành phần, cách lắp và hướng dẫn chăm sóc."], "photo-1664293282001-0363011a3cc9", "Một phụ nữ có mái tóc xoăn, minh họa một kiểu tóc hoàn thiện."),
    }),
    ("quality-fullness", "QUALITY", {
        "en": _translation("Understand quality labels and fullness", "Learn what common hair labels can tell you and which details are better for comparing products.", "Treat labels as a starting point", "Terms such as raw, virgin, Remy and numerical grades are not a universal quality scale. Ask what the seller means and compare evidence for the exact item.", "Compare product-specific evidence", "Ask about processing, weight, length and how full the ends look. Sellers may use quality and drawn labels differently.", ["Request clear photos of the hair and its ends.", "Compare weight, length and number of bundles along with the label."], "photo-1515232009885-bffa6149eb02", "Close view of a curly hair wig showing strand texture and shape."),
        "fr": _translation("Comprendre les labels de qualité et le volume", "Découvrez ce que les termes courants indiquent et quels détails permettent de mieux comparer les produits.", "Considérez les labels comme un point de départ", "Les termes raw, virgin, Remy et les grades numériques ne forment pas une échelle universelle. Demandez leur signification et comparez des preuves sur l’article précis.", "Comparez les preuves propres au produit", "Demandez des précisions sur le traitement, le poids, la longueur et le volume des pointes. Les vendeurs peuvent définir ces termes différemment.", ["Demandez des photos nettes des mèches et des pointes.", "Comparez le poids, la longueur et le nombre de paquets, pas seulement le label."], "photo-1515232009885-bffa6149eb02", "Vue rapprochée d’une perruque bouclée montrant la texture des mèches."),
        "vi": _translation("Hiểu nhãn chất lượng và độ dày tóc", "Tìm hiểu ý nghĩa của các nhãn phổ biến và những thông tin hữu ích hơn để so sánh sản phẩm.", "Coi nhãn là điểm khởi đầu", "Các thuật ngữ raw, virgin, Remy và cấp số không phải thang đo chất lượng chung. Hãy hỏi ý nghĩa của chúng và so sánh bằng chứng của đúng sản phẩm.", "So sánh thông tin cụ thể của sản phẩm", "Hãy hỏi về quy trình xử lý, trọng lượng, độ dài và độ dày ở phần ngọn. Người bán có thể dùng các nhãn này theo cách khác nhau.", ["Yêu cầu ảnh rõ về tóc và phần ngọn.", "So sánh trọng lượng, độ dài và số bó tóc cùng với nhãn."], "photo-1515232009885-bffa6149eb02", "Cận cảnh bộ tóc giả xoăn thể hiện kết cấu của các sợi tóc."),
    }),
    ("length-texture", "LENGTH_TEXTURE", {
        "en": _translation("Choose a length and texture", "Understand how measurement and curl pattern affect the way a style falls when worn.", "Picture the finished fall", "Check how the seller measures length. Wavy and curly hair may appear shorter when worn, so use a measurement photo and your preferred reference.", "Measure to the point you want", "Hold a soft tape where the hair will begin and measure down to where you want the ends to reach. Consider your height and the texture pattern.", ["Check whether the listed length is measured stretched.", "Compare inches and centimeters and ask about the exact item."], "photo-1634746715098-6cafbc6a7a00", "A woman with long curly hair viewed from behind, showing its length and texture."),
        "fr": _translation("Choisir une longueur et une texture", "Comprenez comment les mesures et les boucles influencent le tombé d’une coiffure portée.", "Imaginez le tombé final", "Vérifiez comment le vendeur mesure la longueur. Les cheveux ondulés ou bouclés peuvent sembler plus courts une fois portés; utilisez une photo de mesure et votre référence.", "Mesurez jusqu’au point souhaité", "Placez un ruban souple à l’endroit où les cheveux commenceront et mesurez jusqu’à la longueur voulue. Tenez compte de votre taille et de la texture.", ["Vérifiez si la longueur est mesurée cheveux étirés.", "Comparez pouces et centimètres et posez vos questions sur l’article précis."], "photo-1634746715098-6cafbc6a7a00", "Une femme aux longs cheveux bouclés vue de dos, montrant longueur et texture."),
        "vi": _translation("Chọn độ dài và kết cấu tóc", "Tìm hiểu cách đo và kiểu xoăn ảnh hưởng đến độ rũ của tóc khi sử dụng.", "Hình dung độ rũ sau khi hoàn thiện", "Kiểm tra cách người bán đo độ dài. Tóc gợn sóng và tóc xoăn có thể trông ngắn hơn khi sử dụng; hãy xem ảnh đo và ảnh tham khảo của bạn.", "Đo đến vị trí bạn mong muốn", "Đặt thước dây mềm tại điểm tóc bắt đầu và đo xuống vị trí bạn muốn phần ngọn chạm tới. Hãy cân nhắc chiều cao và kiểu kết cấu.", ["Kiểm tra độ dài được đo khi tóc duỗi thẳng hay không.", "So sánh inch và centimet, đồng thời hỏi về sản phẩm cụ thể."], "photo-1634746715098-6cafbc6a7a00", "Một phụ nữ có mái tóc xoăn dài nhìn từ phía sau, thể hiện độ dài và kết cấu."),
    }),
    ("lace-and-fit", "FIT", {
        "en": _translation("Find a comfortable cap and lace fit", "Measure your head and compare the exact wig's size chart and construction details.", "Measure first; use the product chart", "Use a soft tape around your hairline and nape, then compare your measurement with the size chart for the exact unit. Size labels can vary.", "Check the fit and construction", "Secure your hair as you expect to wear it under the wig. Keep the tape comfortably close without pulling tight, and ask the maker about the chart.", ["Record the measurement in inches and centimeters.", "Check adjustment straps, cap measurements and lace area before ordering."], "photo-1515232009885-bffa6149eb02", "A curly wig shown on a person, illustrating a finished wig fit."),
        "fr": _translation("Trouver une tenue confortable pour la perruque et la lace", "Mesurez votre tête et comparez le tableau des tailles et la construction de la perruque choisie.", "Mesurez d’abord, puis consultez le tableau", "Avec un ruban souple, mesurez autour de la ligne des cheveux et de la nuque, puis comparez avec le tableau de la perruque précise. Les tailles varient.", "Vérifiez la tenue et la construction", "Préparez vos cheveux comme vous les porterez sous la perruque. Gardez le ruban près de la tête sans serrer et demandez conseil au fabricant.", ["Notez la mesure en pouces et en centimètres.", "Vérifiez les sangles, les dimensions du bonnet et la zone de lace."], "photo-1515232009885-bffa6149eb02", "Une perruque bouclée portée, illustrant le résultat final de la tenue."),
        "vi": _translation("Chọn mũ và lace vừa vặn, thoải mái", "Đo vòng đầu và so sánh với bảng kích cỡ cùng cấu tạo của đúng bộ tóc giả.", "Đo trước rồi xem bảng kích cỡ", "Dùng thước dây mềm đo quanh đường chân tóc và gáy, sau đó so sánh với bảng kích cỡ của sản phẩm cụ thể. Nhãn kích cỡ có thể khác nhau.", "Kiểm tra độ vừa vặn và cấu tạo", "Cố định tóc giống như cách bạn sẽ đội tóc giả. Đặt thước sát vừa phải, không kéo chặt và hỏi nhà sản xuất về bảng kích cỡ.", ["Ghi số đo bằng inch và centimet.", "Kiểm tra dây điều chỉnh, kích cỡ mũ và diện tích lace trước khi đặt hàng."], "photo-1515232009885-bffa6149eb02", "Một bộ tóc giả xoăn đang được đội, minh họa độ vừa vặn hoàn thiện."),
    }),
    ("care-and-wear", "CARE", {
        "en": _translation("Care for your hair and wear it comfortably", "Build a gentle care routine around the product instructions and your scalp's comfort.", "Follow product instructions and listen to your scalp", "Use the maker's guidance for washing, heat and storage. Detangle gently and loosen or remove a style that hurts or irritates your scalp.", "Detangle gently from the ends", "Work patiently through tangles with a tool suited to the texture. Follow the maker's guidance for cleansing, conditioning, drying and storage.", ["Avoid pulling through knots, especially near a delicate base.", "Repeated tension can damage hair; loosen a painful style and seek professional advice if discomfort persists."], "photo-1680670500665-22e480bcb0fa", "Wooden hair combs used for gentle detangling and hair care."),
        "fr": _translation("Entretenir vos cheveux et les porter confortablement", "Adoptez une routine douce selon les instructions du produit et le confort de votre cuir chevelu.", "Suivez les instructions et écoutez votre cuir chevelu", "Suivez les conseils du fabricant pour le lavage, la chaleur et le rangement. Démêlez doucement et desserrez ou retirez une coiffure douloureuse ou irritante.", "Démêlez doucement en partant des pointes", "Démêlez patiemment avec un outil adapté à la texture. Suivez les consignes du fabricant pour le lavage, l’après-shampoing, le séchage et le rangement.", ["Ne tirez pas sur les nœuds, surtout près d’une base délicate.", "Une tension répétée peut abîmer les cheveux; desserrez une coiffure douloureuse et demandez conseil si l’inconfort persiste."], "photo-1680670500665-22e480bcb0fa", "Peignes en bois utilisés pour démêler doucement et entretenir les cheveux."),
        "vi": _translation("Chăm sóc tóc và sử dụng thoải mái", "Xây dựng quy trình chăm sóc nhẹ nhàng theo hướng dẫn sản phẩm và cảm giác thoải mái của da đầu.", "Làm theo hướng dẫn và lắng nghe da đầu", "Làm theo hướng dẫn của nhà sản xuất về việc gội, dùng nhiệt và bảo quản. Gỡ rối nhẹ nhàng, nới lỏng hoặc tháo kiểu tóc gây đau hay kích ứng.", "Gỡ rối nhẹ nhàng từ phần ngọn", "Kiên nhẫn gỡ rối bằng dụng cụ phù hợp với kết cấu tóc. Làm theo hướng dẫn của nhà sản xuất về làm sạch, dưỡng, sấy và bảo quản.", ["Tránh kéo mạnh qua nút rối, nhất là gần phần nền mỏng manh.", "Lực kéo lặp lại có thể làm hư tóc; hãy nới kiểu tóc gây đau và hỏi chuyên gia nếu khó chịu kéo dài."], "photo-1680670500665-22e480bcb0fa", "Những chiếc lược gỗ được dùng để gỡ rối nhẹ nhàng và chăm sóc tóc."),
    }),
]


def upgrade() -> None:
    op.create_table(
        "guides",
        sa.Column("slug", sa.String(), nullable=False),
        sa.Column("topic", sa.String(), nullable=False),
        sa.Column("supplier_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("author_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("status", sa.String(length=24), nullable=False),
        sa.Column("content_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("published_content_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("rejection_note", sa.Text(), nullable=True),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["author_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["supplier_id"], ["suppliers.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("slug"),
    )
    op.create_index("ix_guides_slug", "guides", ["slug"], unique=True)
    op.create_index("ix_guides_topic", "guides", ["topic"], unique=False)
    op.create_index("ix_guides_status", "guides", ["status"], unique=False)
    op.create_index("ix_guides_supplier_id", "guides", ["supplier_id"], unique=False)

    bind = op.get_bind()
    admin_id = bind.execute(sa.text("SELECT id FROM users WHERE role = 'ADMIN' ORDER BY created_at LIMIT 1")).scalar()
    if admin_id is None:
        admin_id = bind.execute(sa.text("SELECT id FROM users ORDER BY created_at LIMIT 1")).scalar()
    table = sa.table(
        "guides",
        sa.column("id", postgresql.UUID(as_uuid=True)),
        sa.column("slug", sa.String()),
        sa.column("topic", sa.String()),
        sa.column("supplier_id", postgresql.UUID(as_uuid=True)),
        sa.column("author_id", postgresql.UUID(as_uuid=True)),
        sa.column("status", sa.String()),
        sa.column("content_json", postgresql.JSONB()),
        sa.column("published_content_json", postgresql.JSONB()),
        sa.column("published_at", sa.DateTime(timezone=True)),
    )
    now = bind.execute(sa.text("SELECT now()")).scalar()
    rows = []
    for slug, topic, translations in GUIDES:
        imported = json.loads((Path(__file__).resolve().parents[2] / "app/data/legacy_guides.json").read_text(encoding="utf-8"))[slug]
        for locale in ("en", "fr", "vi"):
            imported[locale]["hero_image"] = translations[locale]["hero_image"]
            imported[locale]["rights_confirmed"] = True
        rows.append({
            "id": uuid.uuid5(uuid.NAMESPACE_URL, f"hiar-guide:{slug}"),
            "slug": slug,
            "topic": topic,
            "supplier_id": None,
            "author_id": admin_id,
            "status": "PUBLISHED",
            "content_json": imported,
            "published_content_json": imported,
            "published_at": now,
        })
    bind.execute(table.insert(), rows)


def downgrade() -> None:
    op.drop_index("ix_guides_supplier_id", table_name="guides")
    op.drop_index("ix_guides_status", table_name="guides")
    op.drop_index("ix_guides_topic", table_name="guides")
    op.drop_index("ix_guides_slug", table_name="guides")
    op.drop_table("guides")
