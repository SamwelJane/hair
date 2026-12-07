"""Research notes and unapproved starter copy for initial legal-page drafts.

These records are intentionally created as DRAFT. The market references are
starting points for review, not a claim that Hiar Business is compliant with
every cited law or that the law applies to every processing activity.
"""

from typing import Any

LANGUAGES = ("en", "fr", "vi")

COUNTRY_REFERENCES: dict[str, dict[str, Any]] = {
    "KE": {
        "names": {"en": "Kenya", "fr": "Kenya", "vi": "Kenya"},
        "framework": "Data Protection Act, 2019 (No. 24 of 2019)",
        "url": "https://www.odpc.go.ke/data-protection-laws-kenya/",
    },
    "CM": {
        "names": {"en": "Cameroon", "fr": "Cameroun", "vi": "Cameroon"},
        "framework": "Law No. 2024/017 of 23 December 2024 relating to Personal Data Protection in Cameroon",
        "url": "https://prc.cm/en/multimedia/documents/10271-law-n-2024-017-of-23-12-2024-web",
    },
    "GH": {
        "names": {"en": "Ghana", "fr": "Ghana", "vi": "Ghana"},
        "framework": "Data Protection Act, 2012 (Act 843)",
        "url": "https://dataprotection.org.gh/wp-content/uploads/2025/05/Data-Protection-Act-2012-Act-843.pdf",
    },
    "CI": {
        "names": {"en": "Côte d’Ivoire", "fr": "Côte d’Ivoire", "vi": "Côte d’Ivoire"},
        "framework": "Law No. 2013-450 of 19 June 2013 on the protection of personal data",
        "url": "https://artci.ci/en/category/reference-texts/laws/",
    },
    "GN": {
        "names": {"en": "Guinea", "fr": "Guinée", "vi": "Guinea"},
        "framework": "Law L/2016/037/AN of 28 July 2016 on cybersecurity and personal data protection",
        "url": "https://mceni.gov.gn/file/2026/09/Loi-L-2016-037-AN-relative-a-la-Cybersecurite-et-protection-des-donnees-a-caractere-personnel.pdf",
    },
    "SN": {
        "names": {"en": "Senegal", "fr": "Sénégal", "vi": "Senegal"},
        "framework": "Law No. 2008-12 of 25 January 2008 on the protection of personal data",
        "url": "https://www.cdp.sn/legislation/textes-legislatifs",
    },
    "ZA": {
        "names": {"en": "South Africa", "fr": "Afrique du Sud", "vi": "Nam Phi"},
        "framework": "Protection of Personal Information Act, 2013 (Act 4 of 2013)",
        "url": "https://inforegulator.org.za/acts/",
    },
    "GA": {
        "names": {"en": "Gabon", "fr": "Gabon", "vi": "Gabon"},
        "framework": "Law No. 025/2023 amending Law No. 001/2011 on the protection of personal data",
        "url": "https://journal-officiel.ga/20085-025-2023-/",
    },
    "CG": {
        "names": {"en": "Republic of the Congo", "fr": "République du Congo", "vi": "Cộng hòa Congo"},
        "framework": "Law No. 29-2019 of 10 October 2019 on the protection of personal data",
        "url": "https://sgg.cg/JO/2019/congo-jo-2019-45.pdf",
    },
    "CD": {
        "names": {"en": "Democratic Republic of the Congo", "fr": "République démocratique du Congo", "vi": "Cộng hòa Dân chủ Congo"},
        "framework": "Ordinance-Law No. 23/010 of 13 March 2023 establishing the Digital Code",
        "url": "https://economienumerique.gouv.cd/mediatheque/documents",
    },
}

TERMS_REFERENCES: dict[str, dict[str, str]] = {
    "KE": {
        "framework": "Consumer Protection Act, No. 46 of 2012",
        "url": "https://www.parliament.go.ke/sites/default/files/2017-06/ConsumerProtectionActNo46of2012.pdf",
    },
    "CM": {
        "framework": "Law No. 2010/021 of 21 December 2010 governing electronic commerce",
        "url": "https://www.mincommerce.gov.cm/sites/default/files/documents/loi-n-2010-021-du-21-decembre-2010-regissant-le-commerce-electronique-au-cameroun.pdf",
    },
    "GH": {
        "framework": "Electronic Transactions Act, 2008 (Act 772)",
        "url": "https://www.csa.gov.gh/resources/Electronic%20Transactions%20Act.pdf",
    },
    "CI": {
        "framework": "Law No. 2013-546 of 30 July 2013 on electronic transactions",
        "url": "https://www.autoritedeprotection.ci/lois/",
    },
    "GN": {
        "framework": "Law L/2016/035/AN on electronic transactions",
        "url": "https://www.anssi.gov.gn/wp-content/uploads/2025/03/loi_l-2016-035-an_relative_aux_transactions_electroniques.pdf",
    },
    "SN": {
        "framework": "Law No. 2008-08 of 25 January 2008 on electronic transactions",
        "url": "https://www.vie-publique.sn/documents/8429/loi-n-2008-08-du-25-janvier-2008-sur-les-transactions-electroniques-au-senegal",
    },
    "ZA": {
        "framework": "Consumer Protection Act 68 of 2008",
        "url": "https://www.gov.za/documents/consumer-protection-act",
    },
    "GA": {
        "framework": "Law No. 025/2021 of 28 December 2021 regulating electronic transactions",
        "url": "https://journal-officiel.ga/18190-025-2021-/",
    },
    "CG": {
        "framework": "Law No. 36-2024 of 11 October 2024 on consumer protection",
        "url": "https://www.commerce.gouv.cg/fr/lois/",
    },
    "CD": {
        "framework": "Ordinance-Law No. 23/010 of 13 March 2023 establishing the Digital Code, including electronic commerce",
        "url": "https://economienumerique.gouv.cd/mediatheque/documents",
    },
}

_COPY: dict[str, dict[str, str]] = {
    "en": {
        "privacy_title": "Privacy Notice",
        "privacy_summary": "Unapproved draft describing the customer data used to operate Hiar Business orders and fulfilment.",
        "privacy_data_heading": "Data used in the service",
        "privacy_data_body": "Depending on how you use the service, this can include account name and contact details, delivery address, order and product details, payment references or proof, customer support messages, and parcel inspection records such as photographs and weight.",
        "privacy_use_heading": "Why the data is used",
        "privacy_use_body": "We use information to create and protect accounts, take and fulfil orders, coordinate supplier production, payments, shipping and customs, provide support, investigate disputes, prevent misuse, and meet applicable record-keeping duties.",
        "privacy_sharing_heading": "Service providers and cross-border handling",
        "privacy_sharing_body": "Information needed for an order may be shared with its supplier, warehouse, freight and delivery providers, payment providers, and customer-support providers. Fulfilment can involve Vietnam and other countries. Confirm the complete provider list, transfer safeguards, and any required notices before publication.",
        "privacy_retention_heading": "Retention and requests",
        "privacy_retention_body": "This draft does not set final retention periods. Order, payment, customs, security, and audit records may need different retention periods. Confirm each period, the available rights and response times, and the identity checks for requests before publication.",
        "privacy_law_heading": "Local privacy-law review required",
        "privacy_law_body": "This draft references {framework}. A qualified reviewer must confirm whether and how it applies, identify the responsible legal entity and privacy contact, verify rights and complaint routes, and approve the cross-border data wording before publication.",
        "terms_title": "Terms of Service",
        "terms_summary": "Unapproved draft describing the main stages of buying hair products through Hiar Business.",
        "terms_order_heading": "Products and orders",
        "terms_order_body": "Product descriptions, specifications, availability, custom options, and any production estimate are shown with the relevant item or order. An order is subject to the confirmation shown at checkout. The supplier and fulfilment route can vary by product.",
        "terms_price_heading": "Price, payment, delivery, and import charges",
        "terms_price_body": "Before payment, checkout presents the available product, delivery, handling, and estimated import-charge information for the selected destination and currency. Customs estimates are not a final assessment by a government authority. Confirm the charge breakdown and responsibility for any additional assessment for each market before publication.",
        "terms_cancel_heading": "Cancellations, returns, and refunds",
        "terms_cancel_body": "The applicable cancellation, return, and refund process must be shown for the order and must preserve any consumer rights that cannot legally be waived. Confirm country-specific timelines, exclusions, fees, and complaint handling before publishing a local edition.",
        "terms_delivery_heading": "Shipping and delivery",
        "terms_delivery_body": "Delivery estimates depend on production, consolidation, international transport, customs processing, and local delivery. The tracking page provides available shipment milestones. Confirm when risk passes, how delays and loss are handled, and which delivery terms apply in each destination.",
        "terms_law_heading": "Destination-country review required",
        "terms_law_body": "The initial research reference for {country} is {framework}. Before publishing this country edition, a qualified reviewer must confirm whether and how it applies, together with other mandatory consumer, electronic-commerce, import and customs rules, the contracting entity, governing-law wording, dispute forum, and legally required notices.",
        "global_name": "Global interim edition",
        "global_privacy_law": "international privacy and data-protection requirements applicable to the service",
        "global_terms_law": "the mandatory consumer, electronic-commerce, import, and contract rules that apply to the customer and order",
        "global_law_heading": "Global interim scope",
        "global_law_body": "This interim draft is general information for markets without a published local edition. It does not determine governing law or replace local mandatory rights. Confirm the contracting entity, applicable laws, and market-specific notices before publication.",
    },
    "fr": {
        "privacy_title": "Avis de confidentialité",
        "privacy_summary": "Projet non approuvé décrivant les données client utilisées pour gérer les commandes et leur traitement par Hiar Business.",
        "privacy_data_heading": "Données utilisées par le service",
        "privacy_data_body": "Selon votre utilisation du service, ces données peuvent comprendre le nom et les coordonnées du compte, l’adresse de livraison, les détails de commande et de produit, les références ou justificatifs de paiement, les messages au support et les données d’inspection des colis, telles que des photos et le poids.",
        "privacy_use_heading": "Utilisation des données",
        "privacy_use_body": "Nous utilisons les informations pour créer et sécuriser les comptes, recevoir et exécuter les commandes, coordonner la production des fournisseurs, les paiements, l’expédition et les formalités douanières, fournir de l’assistance, traiter les litiges, prévenir les abus et respecter les obligations de conservation applicables.",
        "privacy_sharing_heading": "Prestataires et transferts internationaux",
        "privacy_sharing_body": "Les informations nécessaires à une commande peuvent être communiquées à son fournisseur, aux entrepôts, aux transporteurs et livreurs, aux prestataires de paiement et d’assistance. Le traitement peut impliquer le Vietnam et d’autres pays. Vérifiez la liste complète des prestataires, les garanties de transfert et les informations à fournir avant publication.",
        "privacy_retention_heading": "Conservation et demandes",
        "privacy_retention_body": "Ce projet ne fixe pas les durées définitives de conservation. Les données de commande, paiement, douane, sécurité et audit peuvent nécessiter des durées différentes. Confirmez chaque durée, les droits applicables, les délais de réponse et les vérifications d’identité avant publication.",
        "privacy_law_heading": "Vérification de la législation locale requise",
        "privacy_law_body": "Ce projet fait référence à {framework}. Un spécialiste qualifié doit confirmer si et comment ce texte s’applique, identifier l’entité juridique responsable et le contact de confidentialité, vérifier les droits et voies de réclamation, et approuver les informations sur les transferts internationaux avant publication.",
        "terms_title": "Conditions de service",
        "terms_summary": "Projet non approuvé décrivant les principales étapes d’achat de produits capillaires auprès de Hiar Business.",
        "terms_order_heading": "Produits et commandes",
        "terms_order_body": "Les descriptions, caractéristiques, disponibilités, options personnalisées et estimations de production figurent avec le produit ou la commande concernés. Une commande est soumise à la confirmation affichée au paiement. Le fournisseur et l’itinéraire de traitement peuvent varier selon le produit.",
        "terms_price_heading": "Prix, paiement, livraison et frais d’importation",
        "terms_price_body": "Avant le paiement, le récapitulatif présente les informations disponibles sur le produit, la livraison, la manutention et les frais d’importation estimés pour la destination et la devise choisies. Une estimation douanière ne constitue pas une décision définitive d’une autorité publique. Confirmez la ventilation des frais et la responsabilité de tout complément pour chaque marché avant publication.",
        "terms_cancel_heading": "Annulations, retours et remboursements",
        "terms_cancel_body": "La procédure d’annulation, de retour et de remboursement applicable doit être indiquée pour la commande et préserver tout droit du consommateur auquel il ne peut légalement être renoncé. Confirmez les délais, exceptions, frais et procédures de réclamation propres à chaque pays avant la publication d’une édition locale.",
        "terms_delivery_heading": "Expédition et livraison",
        "terms_delivery_body": "Les délais de livraison dépendent de la production, du groupage, du transport international, du traitement douanier et de la livraison locale. La page de suivi présente les étapes disponibles. Confirmez le transfert des risques, le traitement des retards et pertes et les conditions de livraison applicables dans chaque destination.",
        "terms_law_heading": "Vérification du pays de destination requise",
        "terms_law_body": "La première référence examinée pour {country} est {framework}. Avant de publier cette édition, un spécialiste qualifié doit confirmer si et comment elle s’applique, ainsi que les autres règles impératives de protection des consommateurs, de commerce électronique, d’importation et de douane, l’entité contractante, le droit applicable, le tribunal compétent et les avis obligatoires.",
        "global_name": "Édition provisoire mondiale",
        "global_privacy_law": "les exigences internationales relatives à la confidentialité et à la protection des données applicables au service",
        "global_terms_law": "les règles impératives de consommation, de commerce électronique, d’importation et de contrat applicables au client et à la commande",
        "global_law_heading": "Portée provisoire mondiale",
        "global_law_body": "Ce projet provisoire fournit des informations générales aux marchés sans édition locale publiée. Il ne détermine pas le droit applicable et ne remplace aucun droit local impératif. Confirmez l’entité contractante, les lois applicables et les avis propres au marché avant publication.",
    },
    "vi": {
        "privacy_title": "Thông báo quyền riêng tư",
        "privacy_summary": "Bản dự thảo chưa được phê duyệt, mô tả dữ liệu khách hàng được dùng để vận hành đơn hàng và xử lý giao hàng của Hiar Business.",
        "privacy_data_heading": "Dữ liệu được sử dụng trong dịch vụ",
        "privacy_data_body": "Tùy cách bạn sử dụng dịch vụ, dữ liệu có thể gồm tên và thông tin liên hệ tài khoản, địa chỉ giao hàng, chi tiết đơn hàng và sản phẩm, mã tham chiếu hoặc bằng chứng thanh toán, tin nhắn hỗ trợ khách hàng và hồ sơ kiểm tra bưu kiện như ảnh và trọng lượng.",
        "privacy_use_heading": "Mục đích sử dụng dữ liệu",
        "privacy_use_body": "Chúng tôi sử dụng thông tin để tạo và bảo vệ tài khoản, tiếp nhận và hoàn tất đơn hàng, điều phối sản xuất của nhà cung cấp, thanh toán, vận chuyển và thủ tục hải quan, hỗ trợ khách hàng, giải quyết tranh chấp, ngăn chặn lạm dụng và thực hiện nghĩa vụ lưu trữ hồ sơ áp dụng.",
        "privacy_sharing_heading": "Nhà cung cấp dịch vụ và xử lý xuyên biên giới",
        "privacy_sharing_body": "Thông tin cần thiết cho đơn hàng có thể được chia sẻ với nhà cung cấp sản phẩm, kho hàng, đơn vị vận chuyển và giao hàng, nhà cung cấp thanh toán và hỗ trợ khách hàng. Việc hoàn tất đơn hàng có thể liên quan đến Việt Nam và các quốc gia khác. Hãy xác nhận danh sách đầy đủ các nhà cung cấp, biện pháp bảo vệ khi chuyển dữ liệu và các thông báo cần thiết trước khi xuất bản.",
        "privacy_retention_heading": "Lưu trữ và yêu cầu của bạn",
        "privacy_retention_body": "Bản dự thảo này chưa quy định thời hạn lưu trữ cuối cùng. Hồ sơ đơn hàng, thanh toán, hải quan, bảo mật và kiểm toán có thể cần thời hạn khác nhau. Hãy xác nhận từng thời hạn, các quyền hiện có, thời gian phản hồi và bước xác minh danh tính trước khi xuất bản.",
        "privacy_law_heading": "Cần rà soát luật bảo vệ dữ liệu tại địa phương",
        "privacy_law_body": "Bản dự thảo tham chiếu {framework}. Chuyên gia đủ năng lực cần xác nhận luật có áp dụng và áp dụng như thế nào, xác định pháp nhân chịu trách nhiệm và đầu mối quyền riêng tư, kiểm tra quyền và kênh khiếu nại, đồng thời phê duyệt nội dung chuyển dữ liệu xuyên biên giới trước khi xuất bản.",
        "terms_title": "Điều khoản dịch vụ",
        "terms_summary": "Bản dự thảo chưa được phê duyệt, mô tả các bước chính khi mua sản phẩm tóc qua Hiar Business.",
        "terms_order_heading": "Sản phẩm và đơn hàng",
        "terms_order_body": "Mô tả, thông số, tình trạng hàng, tùy chọn đặt riêng và thời gian sản xuất dự kiến được hiển thị cùng sản phẩm hoặc đơn hàng liên quan. Đơn hàng tuân theo thông tin xác nhận tại bước thanh toán. Nhà cung cấp và lộ trình xử lý có thể khác nhau theo từng sản phẩm.",
        "terms_price_heading": "Giá, thanh toán, giao hàng và phí nhập khẩu",
        "terms_price_body": "Trước khi thanh toán, trang thanh toán hiển thị thông tin hiện có về sản phẩm, giao hàng, xử lý và khoản phí nhập khẩu ước tính theo quốc gia nhận hàng và tiền tệ đã chọn. Ước tính hải quan không phải là quyết định cuối cùng của cơ quan nhà nước. Hãy xác nhận bảng phí và trách nhiệm đối với khoản thu bổ sung tại mỗi thị trường trước khi xuất bản.",
        "terms_cancel_heading": "Hủy đơn, trả hàng và hoàn tiền",
        "terms_cancel_body": "Quy trình hủy đơn, trả hàng và hoàn tiền áp dụng phải được nêu cho đơn hàng và không được loại bỏ quyền lợi người tiêu dùng mà pháp luật không cho phép từ bỏ. Hãy xác nhận thời hạn, trường hợp loại trừ, khoản phí và cách xử lý khiếu nại tại từng quốc gia trước khi xuất bản phiên bản địa phương.",
        "terms_delivery_heading": "Vận chuyển và giao hàng",
        "terms_delivery_body": "Thời gian giao hàng phụ thuộc vào sản xuất, gom hàng, vận chuyển quốc tế, xử lý hải quan và giao hàng nội địa. Trang theo dõi hiển thị các mốc vận chuyển hiện có. Hãy xác nhận thời điểm chuyển giao rủi ro, cách xử lý chậm trễ và thất lạc, cùng điều kiện giao hàng tại từng quốc gia.",
        "terms_law_heading": "Cần rà soát theo luật quốc gia nhận hàng",
        "terms_law_body": "Tài liệu tham khảo ban đầu được tìm hiểu cho {country} là {framework}. Trước khi xuất bản phiên bản này, chuyên gia đủ năng lực cần xác nhận luật có áp dụng và áp dụng như thế nào, cùng các quy định bắt buộc khác về người tiêu dùng, thương mại điện tử, nhập khẩu và hải quan, pháp nhân giao kết hợp đồng, luật điều chỉnh, cơ quan giải quyết tranh chấp và thông báo bắt buộc.",
        "global_name": "Phiên bản tạm thời toàn cầu",
        "global_privacy_law": "các yêu cầu quốc tế về quyền riêng tư và bảo vệ dữ liệu áp dụng cho dịch vụ",
        "global_terms_law": "các quy định bắt buộc về người tiêu dùng, thương mại điện tử, nhập khẩu và hợp đồng áp dụng cho khách hàng và đơn hàng",
        "global_law_heading": "Phạm vi tạm thời toàn cầu",
        "global_law_body": "Bản dự thảo tạm thời này cung cấp thông tin chung cho các thị trường chưa có phiên bản địa phương được xuất bản. Tài liệu không xác định luật điều chỉnh và không thay thế quyền bắt buộc tại địa phương. Hãy xác nhận pháp nhân giao kết, luật áp dụng và thông báo theo từng thị trường trước khi xuất bản.",
    },
}


def draft_translations(
    document_type: str, country_code: str, country_name_override: str | None = None
) -> dict[str, dict[str, Any]]:
    global_scope = country_code == "GLOBAL"
    framework = (
        _COPY["en"]["global_privacy_law"]
        if global_scope
        else COUNTRY_REFERENCES.get(country_code, {}).get("framework", "local data-protection requirements")
    )
    result: dict[str, dict[str, Any]] = {}
    for locale in LANGUAGES:
        copy = _COPY[locale]
        country_name = copy["global_name"] if global_scope else (
            COUNTRY_REFERENCES.get(country_code, {}).get("names", {}).get(locale)
            or country_name_override
            or country_code
        )
        if document_type == "privacy":
            sections = [
                {
                    "heading": copy["privacy_data_heading"],
                    "paragraphs": [copy["privacy_data_body"]],
                    "bullets": [],
                },
                {
                    "heading": copy["privacy_use_heading"],
                    "paragraphs": [copy["privacy_use_body"]],
                    "bullets": [],
                },
                {
                    "heading": copy["privacy_sharing_heading"],
                    "paragraphs": [copy["privacy_sharing_body"]],
                    "bullets": [],
                },
                {
                    "heading": copy["privacy_retention_heading"],
                    "paragraphs": [copy["privacy_retention_body"]],
                    "bullets": [],
                },
                {
                    "heading": copy["global_law_heading"] if global_scope else copy["privacy_law_heading"],
                    "paragraphs": [
                        copy["global_law_body"]
                        if global_scope
                        else copy["privacy_law_body"].format(framework=framework)
                    ],
                    "bullets": [],
                },
            ]
            result[locale] = {
                "title": copy["privacy_title"],
                "summary": copy["privacy_summary"],
                "sections": sections,
            }
        else:
            terms_framework = TERMS_REFERENCES.get(country_code, {}).get(
                "framework", "market-specific consumer and e-commerce rules"
            ) if not global_scope else ""
            terms_sections = [
                {
                    "heading": copy["terms_order_heading"],
                    "paragraphs": [copy["terms_order_body"]],
                    "bullets": [],
                },
                {
                    "heading": copy["terms_price_heading"],
                    "paragraphs": [copy["terms_price_body"]],
                    "bullets": [],
                },
                {
                    "heading": copy["terms_cancel_heading"],
                    "paragraphs": [copy["terms_cancel_body"]],
                    "bullets": [],
                },
                {
                    "heading": copy["terms_delivery_heading"],
                    "paragraphs": [copy["terms_delivery_body"]],
                    "bullets": [],
                },
                {
                    "heading": copy["global_law_heading"] if global_scope else copy["terms_law_heading"],
                    "paragraphs": [
                        copy["global_law_body"]
                        if global_scope
                        else copy["terms_law_body"].format(
                            country=country_name, framework=terms_framework
                        )
                    ],
                    "bullets": [],
                },
            ]
            result[locale] = {
                "title": copy["terms_title"],
                "summary": copy["terms_summary"],
                "sections": terms_sections,
            }
    return result


def draft_source_references(country_code: str, document_type: str) -> list[dict[str, str]]:
    if country_code == "GLOBAL":
        if document_type == "privacy":
            return [
                {
                    "label": "International Covenant on Civil and Political Rights, Article 17 (UN OHCHR)",
                    "url": "https://www.ohchr.org/en/instruments-mechanisms/instruments/international-covenant-civil-and-political-rights",
                }
            ]
        return [
            {
                "label": "United Nations Guidelines for Consumer Protection (UNCTAD)",
                "url": "https://unctad.org/topic/competition-and-consumer-protection/un-guidelines-for-consumer-protection",
            }
        ]
    references = TERMS_REFERENCES if document_type == "terms" else COUNTRY_REFERENCES
    reference = references.get(country_code)
    if reference is None:
        return []
    sources = [{"label": reference["framework"], "url": reference["url"]}]
    if document_type == "terms":
        return sources
    if country_code == "CG":
        sources.append(
            {
                "label": "Law No. 5-2025 creating the National Commission for Personal Data Protection",
                "url": "https://sgg.cg/JO/2025/congo-jo-2025-15.pdf",
            }
        )
    return sources
