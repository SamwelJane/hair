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

FRENCH_COUNTRY_DELIVERY: dict[str, str] = {
    "KE": "au Kenya",
    "CM": "au Cameroun",
    "GH": "au Ghana",
    "CI": "en Côte d’Ivoire",
    "GN": "en Guinée",
    "SN": "au Sénégal",
    "ZA": "en Afrique du Sud",
    "GA": "au Gabon",
    "CG": "en République du Congo",
    "CD": "en République démocratique du Congo",
}

_COPY: dict[str, dict[str, str]] = {
    "en": {
        "privacy_title": "Privacy Notice",
        "privacy_summary": "Unapproved draft describing the customer data used to operate Hiar Business orders and fulfilment.",
        "privacy_data_heading": "Data used in the service",
        "privacy_data_body": "For orders whose destination is {country}, we use account name, email, phone number, salted bcrypt password hash, delivery address, order and product details, support messages, and parcel inspection photographs and weight. Passwords are stored as salted hashes, not readable text; delivery details are held with the order and, if saved, in the account address book; payment references or receipts are held with the payment record; inspection photos and weights are held in Vietnam warehouse records. Depending on the payment option shown at checkout, we also receive a transaction reference, confirmation, or uploaded receipt. We do not collect or store payment card numbers on this platform.",
        "privacy_use_heading": "Why the data is used",
        "privacy_use_body": "We use this information to authenticate accounts, send order receipts, coordinate product production and quality checks, verify payment, arrange delivery and customs clearance for orders with {country} as the destination, send shipment milestone messages (including WhatsApp where enabled), answer support requests, resolve disputes, prevent fraud or misuse, and meet applicable record-keeping duties.",
        "privacy_sharing_heading": "Service providers and cross-border handling",
        "privacy_sharing_body": "We share only information needed for the order with the relevant supplier, warehouse, freight and local delivery providers, payment provider, and support provider. Vietnam factories receive product specifications, quantities, and masked initials, not the customer's full name, phone number, email, or delivery address. Physical freight labels use masked initials, a tracking code, and destination city. Public tracking displays shipment milestones, not personal contact details. Orders for the {country} market are fulfilled from Vietnam and may pass through a consolidation hub in another country before reaching the selected destination. Confirm the provider list and cross-border safeguards before publication.",
        "privacy_retention_heading": "Retention and requests",
        "privacy_retention_body": "A final retention schedule has not yet been published for the {country} market. We keep order, payment, customs, security, and audit records only for the periods needed to complete orders, handle disputes, and meet applicable obligations; those periods must be confirmed before this notice is published. Signed-in customers can export account, order, and review data, deactivate an account, or request erasure for administrator review. A customer without an account can request erasure using the parcel tracking number and the same phone number or email recorded for that parcel. After an eight-digit code is verified, an administrator reviews the request. The code expires after 10 minutes. Essential delivery details may be retained and restricted until a parcel is delivered or cancelled. For help, contact support@hiarbusiness.com.",
        "privacy_law_heading": "Local privacy-law review required",
        "privacy_law_body": "This country edition uses {framework} as a research reference, not a final legal determination. Before publication, confirm the responsible legal entity, privacy contact, applicable rights and response periods, complaint route, retention schedule, service providers, and safeguards for data handled in Vietnam and any transit or delivery country.",
        "terms_title": "Terms of Service",
        "terms_summary": "Unapproved draft describing the main stages of buying hair products through Hiar Business.",
        "terms_order_heading": "Products and orders",
        "terms_order_body": "Ready-to-ship products are released to the Vietnam fulfilment partner after payment confirmation. Made-to-order options such as length, density, colour, or lace construction usually need 5–14 days of supplier production before quality checks and consolidation. Wholesale minimum quantities and any bulk price tiers shown in the cart and checkout apply to the order. Product specifications, availability, custom options, and order confirmation are shown with the item and at checkout.",
        "terms_price_heading": "Prices, currency, and import charges",
        "terms_price_body": "For an order with destination {country}, checkout shows the total in {currency} and itemizes the product subtotal, applicable handling and protective packaging, destination-specific freight, and any estimated import charges. Freight uses the active shipping rule for the {country} market; the prices and estimates shown for the order at checkout control. Customs and tax amounts are estimates, not a final assessment by a government authority. The recipient may be asked to pay additional charges assessed by the relevant authorities.",
        "terms_payment_heading": "Payment and cancellation",
        "terms_payment_body": "Use a payment method offered at checkout for destination {country}. {payment_methods_sentence} We may verify a transaction reference or uploaded payment receipt, depending on the method. Unpaid orders may be cancelled at any time without a cancellation fee and expire automatically after 24 hours for mobile or other non-bank-transfer payment, or 48 hours when the order is payable only by bank transfer. A paid order can be cancelled through the account while its packages have not yet arrived at our warehouse. Under the current platform rule, cancellation during supplier processing carries a 20% fee; other cancellable stages currently carry no platform cancellation fee. The order record shows the calculated refund. These terms remain subject to mandatory local consumer rights.",
        "terms_returns_heading": "Quality checks, returns, and refunds",
        "terms_returns_body": "Products undergo physical length, weight, and visual inspection at the Vietnam fulfilment hub before departure. Customers may request a return for an unused product with intact lace and tags within 7 days after delivery to the destination country ({country}), using Order History in My Account. Submit a request for review; an approval and any refund amount are confirmed for that order. This process does not limit mandatory rights under {framework} or other applicable local law.",
        "terms_delivery_heading": "Shipping and delivery",
        "terms_delivery_body": "After quality checks in Vietnam, each parcel follows the configured route to the destination country selected at checkout ({country}) and is delivered through its local hub, {hub}. A parcel may be combined with parcels for another country or pass through that country's consolidation hub before continuing to the selected destination, which remains unchanged. The configured international and local delivery estimate is {transit_window}, excluding made-to-order production time, customs delays, or other events outside the carrier's control. Tracking shows the shipment milestones available for the order.",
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
        "privacy_data_body": "Pour les commandes livrées {country_for_delivery}, nous utilisons le nom du compte, l’adresse e-mail, le numéro de téléphone, un hachage bcrypt salé du mot de passe, l’adresse de livraison, les détails des commandes et produits, les messages au support ainsi que les photos et le poids des colis inspectés. Les mots de passe sont conservés sous forme de hachages salés, et non en texte lisible; les coordonnées de livraison sont liées à la commande et, si elles sont enregistrées, au carnet d’adresses du compte; les références et reçus de paiement sont liés au dossier de paiement; les photos et poids d’inspection sont conservés dans les dossiers de l’entrepôt au Vietnam. Selon le moyen de paiement proposé au paiement, nous recevons aussi une référence de transaction, une confirmation ou un reçu transmis. Cette plateforme ne collecte ni ne conserve les numéros de carte bancaire.",
        "privacy_use_heading": "Utilisation des données",
        "privacy_use_body": "Nous utilisons ces informations pour authentifier les comptes, envoyer les reçus de commande, coordonner la production et le contrôle qualité, vérifier les paiements, organiser la livraison {country_for_delivery} et les formalités douanières correspondantes, envoyer les étapes d’expédition (notamment par WhatsApp lorsque cette option est activée), répondre aux demandes d’assistance, régler les litiges, prévenir la fraude ou les abus et respecter les obligations de conservation applicables.",
        "privacy_sharing_heading": "Prestataires et transferts internationaux",
        "privacy_sharing_body": "Nous ne communiquons que les informations nécessaires à la commande au fournisseur concerné, aux entrepôts, aux transporteurs internationaux et locaux, au prestataire de paiement et au support. Les usines vietnamiennes reçoivent les caractéristiques des produits, les quantités et des initiales masquées, mais pas le nom complet, le téléphone, l’adresse e-mail ou l’adresse de livraison du client. Les étiquettes de fret utilisent des initiales masquées, un numéro de suivi et la ville de destination. Le suivi public affiche les étapes d’expédition, sans coordonnées personnelles. Les commandes livrées {country_for_delivery} partent du Vietnam et peuvent passer par un centre de groupage dans un autre pays avant de poursuivre vers leur destination. Confirmez la liste des prestataires et les garanties de transfert avant publication.",
        "privacy_retention_heading": "Conservation et demandes",
        "privacy_retention_body": "Un calendrier définitif de conservation n’a pas encore été publié pour le marché {country}. Les données de commande, paiement, douane, sécurité et audit sont conservées uniquement pendant les durées nécessaires à l’exécution des commandes, au traitement des litiges et au respect des obligations applicables; ces durées doivent être confirmées avant publication. Les clients connectés peuvent exporter leurs données de compte, de commande et d’avis, désactiver leur compte ou demander son effacement, après examen par un administrateur. Sans compte, le client peut demander l’effacement avec le numéro de suivi et le même téléphone ou e-mail que celui enregistré pour le colis. Après vérification d’un code à huit chiffres, un administrateur examine la demande. Le code expire après 10 minutes. Les données essentielles à la livraison peuvent être conservées et limitées jusqu’à la livraison ou l’annulation du colis. Assistance : support@hiarbusiness.com.",
        "privacy_law_heading": "Vérification de la législation locale requise",
        "privacy_law_body": "Cette édition nationale cite {framework} comme piste de recherche, sans trancher son application juridique. Avant publication, confirmez l’entité juridique responsable, le contact confidentialité, les droits et délais de réponse applicables, les recours, les durées de conservation, les prestataires et les garanties applicables aux données traitées au Vietnam ainsi que dans tout pays de transit ou de livraison.",
        "terms_title": "Conditions de service",
        "terms_summary": "Projet non approuvé décrivant les principales étapes d’achat de produits capillaires auprès de Hiar Business.",
        "terms_order_heading": "Produits et commandes",
        "terms_order_body": "Les produits disponibles immédiatement sont remis au partenaire logistique au Vietnam après confirmation du paiement. Les options sur commande, telles que la longueur, la densité, la couleur ou la construction de la dentelle, nécessitent généralement 5 à 14 jours de production avant le contrôle qualité et le groupage. Les quantités minimales de gros et les tarifs dégressifs affichés dans le panier et au paiement s’appliquent à la commande. Les caractéristiques, la disponibilité, les options et la confirmation figurent avec l’article et au paiement.",
        "terms_price_heading": "Prix, devise et frais d’importation",
        "terms_price_body": "Pour les commandes livrées {country_for_delivery}, le récapitulatif affiche le total en {currency} et détaille le sous-total des produits, les frais de manutention et d’emballage de protection applicables, le fret propre à la destination et les frais d’importation estimés. Le fret suit la règle d’expédition active pour le marché {country}; les tarifs et estimations affichés au paiement pour la commande s’appliquent. Les droits et taxes estimés ne sont pas une décision définitive des autorités. Le destinataire peut devoir payer des frais supplémentaires imposés par les autorités compétentes.",
        "terms_payment_heading": "Paiement et annulation",
        "terms_payment_body": "Utilisez un moyen de paiement proposé au paiement pour le marché {country}. {payment_methods_sentence} Selon ce moyen, nous pouvons vérifier une référence de transaction ou un reçu transmis. Une commande non payée peut être annulée à tout moment sans frais d’annulation et expire automatiquement après 24 heures pour un paiement mobile ou autre que par virement bancaire, ou après 48 heures si elle est payable uniquement par virement bancaire. Une commande payée peut être annulée depuis le compte tant que ses colis ne sont pas arrivés à notre entrepôt. Selon la règle actuelle de la plateforme, une annulation pendant la production fournisseur entraîne des frais de 20 %; les autres étapes où l’annulation est possible n’entraînent actuellement pas de frais de plateforme. Le montant calculé du remboursement figure dans le dossier de commande. Les droits impératifs du consommateur dans le pays restent applicables.",
        "terms_returns_heading": "Contrôle qualité, retours et remboursements",
        "terms_returns_body": "Avant leur départ, les produits font l’objet d’un contrôle physique de la longueur, du poids et de l’aspect au centre logistique au Vietnam. Le client peut demander le retour d’un produit non utilisé, avec dentelle et étiquettes intactes, dans les 7 jours suivant sa livraison {country_for_delivery}, depuis l’historique des commandes du compte. La demande est examinée; l’approbation et tout montant remboursé sont confirmés pour la commande concernée. Cette procédure ne limite pas les droits impératifs découlant de {framework} ou d’une autre loi locale applicable.",
        "terms_delivery_heading": "Expédition et livraison",
        "terms_delivery_body": "Après le contrôle qualité au Vietnam, le colis suit l’itinéraire configuré pour le marché {country} et est remis par l’intermédiaire du centre de destination local, {hub}. Il peut être groupé avec des colis destinés à un autre pays ou transiter par son centre avant de poursuivre vers sa destination; la destination choisie par le client reste celle de ce marché. Le délai estimatif configuré pour le transport international et local est de {transit_window}, hors production sur commande, retard douanier ou événement échappant au transporteur. Le suivi affiche les étapes disponibles pour la commande.",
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
        "privacy_data_body": "Đối với đơn giao đến {country}, dữ liệu được sử dụng có thể gồm tên tài khoản, email, số điện thoại, mật khẩu đã băm bằng bcrypt có muối, địa chỉ giao hàng, thông tin sản phẩm và đơn hàng, tin nhắn hỗ trợ, ảnh kiểm tra bưu kiện và trọng lượng. Mật khẩu được lưu dưới dạng chuỗi băm có muối, không lưu ở dạng văn bản có thể đọc; địa chỉ giao hàng được lưu trong đơn và, nếu khách lưu, trong sổ địa chỉ tài khoản; mã tham chiếu hoặc biên lai thanh toán được lưu cùng hồ sơ thanh toán; ảnh và cân nặng kiểm tra được lưu trong hồ sơ kho tại Việt Nam. Tùy phương thức thanh toán hiển thị tại bước thanh toán, chúng tôi cũng nhận mã giao dịch, xác nhận thanh toán hoặc biên lai tải lên. Nền tảng này không thu thập hoặc lưu số thẻ thanh toán.",
        "privacy_use_heading": "Mục đích sử dụng dữ liệu",
        "privacy_use_body": "Chúng tôi sử dụng thông tin để xác thực tài khoản, gửi biên nhận đơn hàng, điều phối sản xuất và kiểm tra chất lượng, xác minh thanh toán, sắp xếp giao hàng và thông quan đến {country}, gửi cập nhật các mốc vận chuyển (bao gồm WhatsApp nếu được bật), phản hồi yêu cầu hỗ trợ, xử lý tranh chấp, ngăn gian lận hoặc lạm dụng và đáp ứng nghĩa vụ lưu trữ hồ sơ áp dụng.",
        "privacy_sharing_heading": "Nhà cung cấp dịch vụ và xử lý xuyên biên giới",
        "privacy_sharing_body": "Chúng tôi chỉ chia sẻ thông tin cần thiết cho đơn hàng với nhà cung cấp liên quan, kho hàng, đơn vị vận chuyển quốc tế và giao hàng nội địa, đơn vị thanh toán và bộ phận hỗ trợ. Nhà máy tại Việt Nam chỉ nhận thông số sản phẩm, số lượng và tên viết tắt đã che bớt; họ không nhận họ tên đầy đủ, số điện thoại, email hoặc địa chỉ giao hàng của khách hàng. Nhãn vận chuyển dùng tên viết tắt đã che bớt, mã theo dõi và thành phố nhận hàng. Trang theo dõi công khai chỉ hiển thị các mốc giao nhận, không hiển thị thông tin liên hệ cá nhân. Đơn đến {country} được xử lý từ Việt Nam và có thể đi qua trung tâm gom hàng ở quốc gia khác trước khi đến {country}. Hãy xác nhận danh sách nhà cung cấp và biện pháp bảo vệ dữ liệu xuyên biên giới trước khi xuất bản.",
        "privacy_retention_heading": "Lưu trữ và yêu cầu của bạn",
        "privacy_retention_body": "{country} hiện chưa có lịch lưu trữ dữ liệu cuối cùng được công bố. Chúng tôi chỉ giữ hồ sơ đơn hàng, thanh toán, hải quan, bảo mật và kiểm toán trong thời gian cần thiết để hoàn tất đơn hàng, xử lý tranh chấp và đáp ứng nghĩa vụ áp dụng; cần xác nhận thời hạn cụ thể trước khi xuất bản thông báo này. Khách hàng đã đăng nhập có thể xuất dữ liệu tài khoản, đơn hàng và đánh giá, vô hiệu hóa tài khoản hoặc gửi yêu cầu xóa để quản trị viên xem xét. Khách không có tài khoản có thể yêu cầu xóa bằng mã theo dõi và cùng số điện thoại hoặc email đã lưu cho bưu kiện. Sau khi xác minh mã tám chữ số, quản trị viên sẽ xem xét yêu cầu. Mã hết hạn sau 10 phút. Thông tin thiết yếu để giao hàng có thể được giữ và hạn chế cho đến khi bưu kiện được giao hoặc hủy. Hỗ trợ: support@hiarbusiness.com.",
        "privacy_law_heading": "Cần rà soát luật bảo vệ dữ liệu tại địa phương",
        "privacy_law_body": "Phiên bản dành cho quốc gia này dùng {framework} làm tài liệu nghiên cứu tham khảo, không phải kết luận pháp lý cuối cùng. Trước khi xuất bản, cần xác nhận pháp nhân chịu trách nhiệm, đầu mối quyền riêng tư, quyền và thời hạn phản hồi áp dụng, kênh khiếu nại, lịch lưu trữ, nhà cung cấp dịch vụ và biện pháp bảo vệ dữ liệu được xử lý tại Việt Nam cũng như các quốc gia trung chuyển hoặc giao hàng.",
        "terms_title": "Điều khoản dịch vụ",
        "terms_summary": "Bản dự thảo chưa được phê duyệt, mô tả các bước chính khi mua sản phẩm tóc qua Hiar Business.",
        "terms_order_heading": "Sản phẩm và đơn hàng",
        "terms_order_body": "Sản phẩm có sẵn được chuyển cho đối tác xử lý đơn hàng tại Việt Nam sau khi xác nhận thanh toán. Tùy chọn đặt làm như độ dài, mật độ, màu sắc hoặc cấu trúc ren thường cần 5–14 ngày sản xuất trước khi kiểm tra chất lượng và gom hàng. Số lượng tối thiểu và mức giá sỉ hiển thị trong giỏ hàng và bước thanh toán sẽ áp dụng cho đơn hàng. Thông số, tình trạng hàng, tùy chọn đặt riêng và xác nhận đơn hàng được hiển thị cùng sản phẩm và tại bước thanh toán.",
        "terms_price_heading": "Giá, tiền tệ và phí nhập khẩu",
        "terms_price_body": "Với đơn giao đến {country}, trang thanh toán hiển thị tổng tiền bằng {currency} và liệt kê tiền sản phẩm, phí xử lý và đóng gói bảo vệ nếu có, phí vận chuyển theo điểm đến và phí nhập khẩu ước tính. Cước vận chuyển áp dụng theo quy tắc giao hàng đang có hiệu lực tại {country}; giá và ước tính hiển thị tại bước thanh toán của đơn hàng sẽ được áp dụng. Ước tính thuế và hải quan không phải quyết định cuối cùng của cơ quan nhà nước. Người nhận có thể phải trả thêm khoản phí do cơ quan có thẩm quyền xác định.",
        "terms_payment_heading": "Thanh toán và hủy đơn",
        "terms_payment_body": "Hãy dùng phương thức thanh toán được cung cấp tại bước thanh toán cho {country}. {payment_methods_sentence} Tùy phương thức, chúng tôi có thể xác minh mã giao dịch hoặc biên lai tải lên. Đơn chưa thanh toán có thể được hủy bất cứ lúc nào mà không mất phí hủy và tự hết hạn sau 24 giờ đối với thanh toán qua ví điện tử hoặc phương thức không phải chuyển khoản ngân hàng, hoặc sau 48 giờ nếu đơn chỉ có thể thanh toán bằng chuyển khoản ngân hàng. Đơn đã thanh toán có thể được hủy từ tài khoản khi bưu kiện chưa đến kho của chúng tôi. Theo quy tắc nền tảng hiện tại, hủy trong giai đoạn nhà cung cấp đang sản xuất sẽ bị tính phí 20%; các giai đoạn khác cho phép hủy hiện không tính phí hủy của nền tảng. Hồ sơ đơn hàng sẽ hiển thị số tiền hoàn được tính. Quy định này vẫn phải tuân theo quyền lợi người tiêu dùng bắt buộc tại địa phương.",
        "terms_returns_heading": "Kiểm tra chất lượng, trả hàng và hoàn tiền",
        "terms_returns_body": "Trước khi gửi đi, sản phẩm được kiểm tra thực tế về độ dài, trọng lượng và hình thức tại trung tâm xử lý ở Việt Nam. Khách hàng có thể yêu cầu trả sản phẩm chưa qua sử dụng, còn nguyên ren và nhãn mác, trong vòng 7 ngày kể từ khi giao hàng tại {country}, bằng mục Lịch sử đơn hàng trong Tài khoản của tôi. Yêu cầu sẽ được xem xét; việc chấp thuận và số tiền hoàn (nếu có) được xác nhận cho từng đơn hàng. Quy trình này không giới hạn quyền bắt buộc theo {framework} hoặc luật địa phương khác có liên quan.",
        "terms_delivery_heading": "Vận chuyển và giao hàng",
        "terms_delivery_body": "Sau khi kiểm tra chất lượng tại Việt Nam, bưu kiện đi theo tuyến đã cấu hình cho {country} và được giao qua điểm nhận hàng địa phương {hub}. Bưu kiện có thể được gom cùng các bưu kiện đến quốc gia khác hoặc trung chuyển qua điểm gom tại quốc gia đó trước khi tiếp tục đến {country}; điểm đến khách đã chọn vẫn là {country}. Thời gian vận chuyển quốc tế và nội địa ước tính theo cấu hình là {transit_window}, chưa tính thời gian sản xuất theo đơn, chậm trễ hải quan hoặc sự kiện ngoài khả năng kiểm soát của đơn vị vận chuyển. Trang theo dõi hiển thị các mốc hiện có của đơn hàng.",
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
    document_type: str,
    country_code: str,
    country_name_override: str | None = None,
    market_context: dict[str, Any] | None = None,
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
        destination_name = country_name if not global_scope else {
            "en": "the selected destination country",
            "fr": "de destination concerné",
            "vi": "quốc gia nhận hàng đã chọn",
        }[locale]
        country_for_delivery = (
            FRENCH_COUNTRY_DELIVERY.get(country_code, f"dans le marché {country_name}")
            if locale == "fr" and not global_scope
            else "dans le marché de destination concerné" if locale == "fr" else destination_name
        )
        context = market_context or {}
        currency_code = str(context.get("currency_code") or "")
        currency_symbol = str(context.get("currency_symbol") or "")
        if currency_code:
            currency = currency_symbol if currency_symbol == currency_code else f"{currency_symbol} ({currency_code})"
        else:
            currency = {
                "en": "the currency selected at checkout",
                "fr": "la devise choisie au paiement",
                "vi": "đơn vị tiền tệ được chọn tại bước thanh toán",
            }[locale]
        hub = str(context.get("local_hub_name") or {
            "en": "the local destination hub",
            "fr": "le centre local de destination",
            "vi": "điểm nhận hàng tại địa phương",
        }[locale])
        min_days = context.get("estimated_days_min")
        max_days = context.get("estimated_days_max")
        if min_days is not None and max_days is not None:
            day_word = {"en": "days", "fr": "jours", "vi": "ngày"}[locale]
            transit_window = f"{min_days}–{max_days} {day_word}"
        else:
            transit_window = {
                "en": "the estimate shown at checkout",
                "fr": "le délai indiqué au paiement",
                "vi": "thời gian hiển thị tại bước thanh toán",
            }[locale]
        method_label_key = {"en": "label", "fr": "label_fr", "vi": "label_vi"}[locale]
        method_labels = [
            str(method.get(method_label_key) or method.get("label") or "").strip()
            for method in (context.get("payment_methods") or [])
            if isinstance(method, dict)
        ]
        method_labels = [label for label in method_labels if label]
        if method_labels:
            payment_methods_sentence = {
                "en": f"The methods currently configured for this market include: {', '.join(method_labels)}. Checkout shows which ones are available for this order.",
                "fr": f"Les moyens actuellement configurés pour ce marché comprennent : {', '.join(method_labels)}. Le paiement indique ceux qui sont disponibles pour cette commande.",
                "vi": f"Các phương thức hiện được cấu hình cho thị trường này gồm: {', '.join(method_labels)}. Bước thanh toán sẽ hiển thị phương thức dùng được cho đơn hàng này.",
            }[locale]
        else:
            payment_methods_sentence = {
                "en": "Checkout lists the local payment methods available for the selected destination.",
                "fr": "Les moyens de paiement locaux disponibles pour la destination choisie sont indiqués au paiement.",
                "vi": "Các phương thức thanh toán địa phương có thể dùng cho điểm đến đã chọn sẽ được hiển thị tại bước thanh toán.",
            }[locale]
        if document_type == "privacy":
            sections = [
                {
                    "heading": copy["privacy_data_heading"],
                    "paragraphs": [copy["privacy_data_body"].format(
                        country=destination_name, country_for_delivery=country_for_delivery
                    )],
                    "bullets": [],
                },
                {
                    "heading": copy["privacy_use_heading"],
                    "paragraphs": [copy["privacy_use_body"].format(
                        country=destination_name, country_for_delivery=country_for_delivery
                    )],
                    "bullets": [],
                },
                {
                    "heading": copy["privacy_sharing_heading"],
                    "paragraphs": [copy["privacy_sharing_body"].format(
                        country=destination_name, country_for_delivery=country_for_delivery
                    )],
                    "bullets": [],
                },
                {
                    "heading": copy["privacy_retention_heading"],
                    "paragraphs": [copy["privacy_retention_body"].format(
                        country=destination_name, country_for_delivery=country_for_delivery
                    )],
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
            ) if not global_scope else {
                "en": "applicable mandatory consumer law",
                "fr": "les règles impératives applicables aux consommateurs",
                "vi": "quy định bắt buộc về người tiêu dùng áp dụng",
            }[locale]
            terms_sections = [
                {
                    "heading": copy["terms_order_heading"],
                    "paragraphs": [copy["terms_order_body"]],
                    "bullets": [],
                },
                {
                    "heading": copy["terms_price_heading"],
                    "paragraphs": [copy["terms_price_body"].format(
                        country=destination_name,
                        currency=currency,
                        country_for_delivery=country_for_delivery,
                    )],
                    "bullets": [],
                },
                {
                    "heading": copy["terms_payment_heading"],
                    "paragraphs": [copy["terms_payment_body"].format(
                        country=destination_name,
                        country_for_delivery=country_for_delivery,
                        payment_methods_sentence=payment_methods_sentence,
                    )],
                    "bullets": [],
                },
                {
                    "heading": copy["terms_returns_heading"],
                    "paragraphs": [copy["terms_returns_body"].format(
                        country=destination_name,
                        framework=terms_framework,
                        country_for_delivery=country_for_delivery,
                    )],
                    "bullets": [],
                },
                {
                    "heading": copy["terms_delivery_heading"],
                    "paragraphs": [copy["terms_delivery_body"].format(
                        country=destination_name,
                        hub=hub,
                        transit_window=transit_window,
                        country_for_delivery=country_for_delivery,
                    )],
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
