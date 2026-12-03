-- =====================================================================
-- SEED DATA: breeders, breeds, cats with pedigrees
-- ---------------------------------------------------------------------
-- Assumptions: tables are empty (ids start at 1; users start at 101).
-- Users are created without a password (unusable), is_active = TRUE,
-- no EmailVerification records are created - verification is not needed.
-- Prices are in hryvnia (UAH).
-- =====================================================================

-- ---------------------------------------------------------------------
-- 1. BREEDER USERS
--    password '!' = unusable password in Django (login is impossible)
-- ---------------------------------------------------------------------
INSERT INTO users_user
    (id, password, last_login, is_superuser, username, first_name, last_name,
     email, is_staff, is_active, date_joined, role)
VALUES
    (101, '!', NULL, FALSE, 'kyiv_coons',   'Olena',   'Kovalenko', 'kyiv.coons@example.com',   FALSE, TRUE, '2026-01-10 10:00:00', 'breeder'),
    (102, '!', NULL, FALSE, 'lviv_britannia','Andriy',  'Melnyk',    'lviv.britannia@example.com',FALSE, TRUE, '2026-01-11 10:00:00', 'breeder'),
    (103, '!', NULL, FALSE, 'praha_cattery','Petra',    'Novakova',  'praha.cattery@example.com', FALSE, TRUE, '2026-01-12 10:00:00', 'breeder'),
    (104, '!', NULL, FALSE, 'gdansk_wild',  'Marek',    'Kowalski',  'gdansk.wild@example.com',   FALSE, TRUE, '2026-01-13 10:00:00', 'breeder'),
    (105, '!', NULL, FALSE, 'berlin_coon',  'Anna',     'Schneider', 'berlin.coon@example.com',   FALSE, TRUE, '2026-01-14 10:00:00', 'breeder');

-- ---------------------------------------------------------------------
-- 2. BREEDS
-- ---------------------------------------------------------------------
INSERT INTO core_breed (id, name, created_at) VALUES
    (1, 'Maine Coon',        '2026-01-10 10:00:00'),
    (2, 'British Shorthair', '2026-01-10 10:00:00'),
    (3, 'Ragdoll',           '2026-01-10 10:00:00'),
    (4, 'Bengal',            '2026-01-10 10:00:00');

-- ---------------------------------------------------------------------
-- 3. BREEDERS
-- ---------------------------------------------------------------------
INSERT INTO core_breeder
    (id, user_id, name, country_code, city, phone, description, created_at)
VALUES
    (1, 101, 'Kyiv Coons',      'UA', 'Kyiv',   '+380441234567', 'Maine Coon cattery since 2015. Healthy, well-socialized kittens with pedigrees.', '2026-01-10 10:05:00'),
    (2, 102, 'Lviv Britannia',  'UA', 'Lviv',   '+380322345678', 'British Shorthair cats in classic colors. All animals are vaccinated.',            '2026-01-11 10:05:00'),
    (3, 103, 'Praha Cattery',   'CZ', 'Prague', '+420222333444', 'A small home cattery of Ragdolls and British Shorthairs. We focus on quality, not quantity.', '2026-01-12 10:05:00'),
    (4, 104, 'Gdansk Wild Cats','PL', 'Gdansk', '+48587654321',  'Bengal cats with a bright rosette pattern; we also breed Ragdolls.',                  '2026-01-13 10:05:00'),
    (5, 105, 'Berlin Coon Haus','DE', 'Berlin', '+493012345678', 'Maine Coons of European and American lines. Genetic testing of all breeding cats.', '2026-01-14 10:05:00');

-- ---------------------------------------------------------------------
-- 4. CATS
--    Columns: id, name, sex, breed_id, breeder_id, birth_date, price (UAH),
--             description, photo_url, status, mother_id, father_id, created_at
--    Inserted by generation so that parents always exist before their kittens.
-- ---------------------------------------------------------------------

-- ===== Generation 1 (line founders, no parents) =====
INSERT INTO core_cat
    (id, name, sex, breed_id, breeder_id, birth_date, price, description, photo_url, status, mother_id, father_id, created_at)
VALUES
    (1,  'Thor',      'male',   1, 1, '2019-03-12', NULL, 'Large Maine Coon, show champion.',                     'https://vivatcoon.com.ua/assets/img/slider/2.jpeg',  'not_for_sale', NULL, NULL, '2026-01-15 12:00:00'),
    (2,  'Freya',     'female', 1, 1, '2019-05-20', NULL, 'Gentle and smart silver-colored female.',               'https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcRZVut2VNFF7KAOsSocSbKF31uxmlp3LgvTIt1y585wJU0r0nqR3NlCtrE&s=10',  'not_for_sale', NULL, NULL, '2026-01-15 12:00:00'),
    (3,  'Odin',      'male',   1, 5, '2018-11-02', NULL, 'Imported sire from an American line.',                 'https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcQxiyAwrLYTm-Xm6QEQk34JDBJDyU6lopgIpjiv0Lljzvw_uFAF3hQ-j0G3&s=10',  'not_for_sale', NULL, NULL, '2026-01-15 12:00:00'),
    (4,  'Hela',      'female', 1, 5, '2019-01-15', NULL, 'Black smoke female with a calm temperament.',           'https://monaco.te.ua/wp-content/uploads/dimchastiy-meyn-kun-17-foto-opis-koshenyat-chornogo-s-rogo-b-logo-chervonogo-kol-or-v-1.jpg',  'not_for_sale', NULL, NULL, '2026-01-15 12:00:00'),
    (5,  'Winston',   'male',   2, 2, '2018-09-09', NULL, 'Classic blue British Shorthair.',                      'https://petchoose.net/uploads/posts/2024-05/britanskaya-korotkosherstnaya.jpg',  'not_for_sale', NULL, NULL, '2026-01-15 12:00:00'),
    (6,  'Victoria',  'female', 2, 2, '2019-02-14', NULL, 'British female with a plush coat.',                    'https://puramur.com.ua/image/catalog/content/blog/article/Brit4.jpg',  'not_for_sale', NULL, NULL, '2026-01-15 12:00:00'),
    (7,  'Merlin',    'male',   3, 3, '2019-04-01', NULL, 'Colorpoint Ragdoll, very gentle.',                     'https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcSkPERX2NLsKAXISixcdYpd3zG5xVp1HtL22ThqqSx2wg&s=10',  'not_for_sale', NULL, NULL, '2026-01-15 12:00:00'),
    (8,  'Luna',      'female', 3, 3, '2019-06-18', NULL, 'Bicolor Ragdoll with blue eyes.',                      'https://ua.cats.com/wp-content/uploads/2020/10/ragdoll-3-768x512.jpg',  'not_for_sale', NULL, NULL, '2026-01-15 12:00:00'),
    (9,  'Simba',     'male',   4, 4, '2019-02-25', NULL, 'Bengal with a golden rosette pattern.',                'https://www.бенгальская-кошка.рф/wp-content/uploads/2022/09/bengal-cat_shutterstock_alexander_evgenyevich.jpg', 'not_for_sale', NULL, NULL, '2026-01-15 12:00:00'),
    -- URL shortened (the original exceeded 200 characters - URLField limit)
    (10, 'Kira',      'female', 4, 4, '2019-07-07', NULL, 'Active Bengal female.',                               'https://static.wixstatic.com/media/10e2ba_d795688b95de4c609c40b25d1c2c113e~mv2.webp', 'not_for_sale', NULL, NULL, '2026-01-15 12:00:00'),
    (11, 'Oliver',    'male',   3, 4, '2020-10-10', NULL, 'Ragdoll sire brought in from another line.',           'https://ua.cats.com/wp-content/uploads/2020/10/ragdoll-4-768x512.jpg', 'not_for_sale', NULL, NULL, '2026-01-15 12:00:00'),
    (12, 'Nala',      'female', 4, 4, '2021-01-09', NULL, 'Snow-colored Bengal female.',                         'https://lapa.shop/wp-content/uploads/2026/06/1781519921879-fnp9-benhalska-iris-01-427x640.jpg.webp', 'not_for_sale', NULL, NULL, '2026-01-15 12:00:00'),
    (13, 'Lancelot',  'male',   2, 3, '2020-08-08', NULL, 'Chocolate-colored British Shorthair.',                 'https://zootovary.ua/getaimage/uploads/2024/11/ffd2c23aba.jpg&h=555', 'not_for_sale', NULL, NULL, '2026-01-15 12:00:00');

-- ===== Generation 2 =====
INSERT INTO core_cat
    (id, name, sex, breed_id, breeder_id, birth_date, price, description, photo_url, status, mother_id, father_id, created_at)
VALUES
    -- Maine Coons: Freya (Kyiv) x Odin (Berlin)  -> Zeus
    (14, 'Zeus',      'male',   1, 1, '2021-04-10', NULL, 'Son of Freya and Odin, line sire.',                  'https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcR8MkNRmm0jT435AOf_lrlHwfOcqTQRJ5XIGhlvuEQMKg84NAYAqJizZeI&s=10', 'not_for_sale', 2,  3,  '2026-01-20 12:00:00'),
    -- Maine Coons: Hela (Berlin) x Thor (Kyiv)  -> Athena
    (15, 'Athena',    'female', 1, 5, '2021-05-03', NULL, 'Daughter of Hela and Thor, show cat.',                'https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcSa3hKK3Ph94cC-LZfTdohqFKAg5tI7YGxNKmZ1K7ebNyHoGlB52eu7nNs&s=10', 'not_for_sale', 4,  1,  '2026-01-20 12:00:00'),
    -- British Shorthairs: Victoria x Winston -> Churchill, Elizabeth
    (16, 'Churchill', 'male',   2, 2, '2021-03-15', NULL, 'Powerful British Shorthair male.',                     'https://zoo-expert.com.ua/image/cache/wp/lp/gray%20british%20cat.webp', 'not_for_sale', 6,  5,  '2026-01-20 12:00:00'),
    (17, 'Elizabeth', 'female', 2, 2, '2021-03-15', NULL, 'Royal female, mother of the next generation.',         'https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcRm81sCoBv4e6552PT3RF60WCN65rv28Gv-vGUC4Wtp25ERrU_X4rAyfMHJ&s=10','not_for_sale', 6,  5,  '2026-01-20 12:00:00'),
    -- Ragdolls: Luna x Merlin -> Cloud, Sapphire
    (18, 'Cloud',     'female', 3, 3, '2021-08-20', NULL, 'Fluffy white Ragdoll female.',                        'https://ua.cats.com/wp-content/uploads/2020/10/ragdoll-1-768x512.jpg', 'not_for_sale', 8,  7,  '2026-01-20 12:00:00'),
    (19, 'Sapphire',  'female', 3, 3, '2021-08-20', NULL, 'Ragdoll with deep blue eyes.',                        'https://content.e-zoo.ua/img/uploads/blog/2024/stattya_390%20(3).jpg', 'not_for_sale', 8,  7,  '2026-01-20 12:00:00'),
    -- Bengals: Kira x Simba -> Tiger
    (20, 'Tiger',     'male',   4, 4, '2021-06-11', NULL, 'Bengal with a high-contrast pattern.',                'https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcT7KJ4bTScuM5oo1wbfjsxmrOS8LGNtrwIXOJF5r5CgVDXv95QGjaBBRL8&s=10', 'not_for_sale', 10, 9,  '2026-01-20 12:00:00');

-- ===== Generation 3 (14 kittens for sale, mixed lines between breeders) =====
--      Prices in hryvnia (approximate Ukrainian market):
--      Maine Coon 28-38k, British Shorthair 16-18k, Ragdoll 32-35k, Bengal 40-45k.
--      Rows 30-34 have an empty photo_url: fill in the photos yourself.
INSERT INTO core_cat
    (id, name, sex, breed_id, breeder_id, birth_date, price, description, photo_url, status, mother_id, father_id, created_at)
VALUES
    -- Athena (Berlin) x Zeus (Kyiv): mother from one breeder, father from another
    (21, 'Loki',    'male',   1, 1, '2025-03-10', 32000, 'Active and playful Maine Coon kitten.',                'https://www.purina.ua/sites/default/files/styles/ttt_image_510/public/2024-01/sitesdefaultfilesstylessquare_medium_440x440public2022-06Maine20Coon.2_0.jpg?itok=jiOohKOM', 'available', 15, 14, '2026-02-01 12:00:00'),
    (22, 'Zara',    'female', 1, 5, '2025-03-10', 38000, 'Affectionate little female, already litter-trained.',   'https://bastet.in.ua/wp-content/uploads/2025/01/img_0198-kopiya1.jpg', 'reserved',  15, 14, '2026-02-01 12:00:00'),
    -- Freya (Kyiv) x Odin (Berlin)
    (23, 'Odette',  'female', 1, 1, '2024-09-05', 28000, 'Calm female looking for a loving family.',             'https://bastet.in.ua/wp-content/uploads/2024/11/img_7503-kopiya1.jpg', 'available', 2,  3,  '2026-02-01 12:00:00'),
    -- Elizabeth (Lviv) x Lancelot (Prague)
    (24, 'Duke',    'male',   2, 2, '2025-01-20', 16000, 'British Shorthair kitten with a plush coat.',         'https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcSDquboueECJoEleexrDj1hC_VPhfrR3-qL3awmB-ae3kL2itYMEtFJa8o&s=10', 'available', 17, 13, '2026-02-05 12:00:00'),
    (25, 'Bella',   'female', 2, 2, '2025-01-20', 18000, 'Has already found a new family.',                    'https://board.if.ua/photo/107/107454/107454a.jpg', 'sold',      17, 13, '2026-02-05 12:00:00'),
    -- Cloud (Prague) x Oliver (Gdansk)
    (26, 'Misty',   'female', 3, 3, '2025-04-12', 35000, 'Sweet little Ragdoll female with blue eyes.',         'https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcR7EQNV---iBtLVPV6Wa16xdZQfQ3i2o1UvliKzGQLsUiyeYFIdPCK9MPk&s=10', 'available', 18, 11, '2026-02-10 12:00:00'),
    -- Sapphire (Prague) x Oliver (Gdansk): mother from Prague, kitten at Gdansk
    (27, 'Milo',    'male',   3, 4, '2025-04-12', 32000, 'Calm Ragdoll who loves to be held.',                  'https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcSixu321G8URwJfDkPeRSJSMZCMfs75J3z-HjJQJmv0k7Di_Mvw0GpvxEA&s=10', 'available', 19, 11, '2026-02-10 12:00:00'),
    -- Nala x Tiger
    (28, 'Rajah',   'male',   4, 4, '2025-02-02', 40000, 'Bengal with a distinct rosette pattern.',             'https://ireland.apollo.olxcdn.com/v1/files/qt4tuksxdqpc-UA/image', 'available', 12, 20, '2026-02-12 12:00:00'),
    (29, 'Cleo',    'female', 4, 4, '2025-02-02', 45000, 'Energetic little Bengal female.',                    'https://lapa.shop/wp-content/uploads/2026/11/goldie55-2.jpg.webp', 'reserved',  12, 20, '2026-02-12 12:00:00'),
    -- Athena (Berlin) x Zeus (Kyiv): second litter
    (30, 'Gandalf', 'male',   1, 5, '2025-08-15', 30000, 'Fluffy and curious Maine Coon with a thick mane.',    'https://purebredkitties.com/cdn/shop/files/1_Sheri_207001_600x.jpg?v=1783053671', 'available', 15, 14, '2026-02-15 12:00:00'),
    -- Elizabeth (Lviv) x Lancelot (Prague): second litter
    (31, 'Daisy',   'female', 2, 2, '2025-09-01', 17000, 'Gentle British Shorthair female with a round face.',  'https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcTU-EmBrUU4ubMYS3hAOIl-4tE3tz1vVcivArZz0v8ufBlXR_MLie2Cc8k&s=10', 'available', 17, 13, '2026-02-15 12:00:00'),
    -- Cloud (Prague) x Oliver (Gdansk): second litter
    (32, 'Pearl',   'female', 3, 3, '2025-06-20', 34000, 'Affectionate Ragdoll female with a silky coat.',      'https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcTVnB501i8Jwalqnb58SdWcvWTXvjm-gzRXpdGObTnEs5VMuVXaDphpOPk&s=10', 'available', 18, 11, '2026-02-18 12:00:00'),
    -- Nala x Tiger: second litter
    (33, 'Leo',     'male',   4, 4, '2025-07-14', 42000, 'Confident young Bengal with golden rosettes.',        'https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcSNg2HAhMEcy3LPKFVpxEYKojlNDxb7BRlcNxFl7awMItinnMlm3rZEBTU&s=10', 'reserved',  12, 20, '2026-02-18 12:00:00'),
    -- Freya (Kyiv) x Odin (Berlin): second litter
    (34, 'Ruby',    'female', 1, 1, '2025-05-18', 29000, 'Social and friendly Maine Coon female.',              'https://purebredkitties.com/cdn/shop/files/3_Oriana_1808014_600x.jpg?v=1787211863', 'available', 2,  3,  '2026-02-20 12:00:00');
