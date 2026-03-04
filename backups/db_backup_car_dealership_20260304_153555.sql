--
-- PostgreSQL database dump
--

\restrict AkcaG5RVM5Na873zZSuOPVbPyTTZbnODRRIGElZQYZFQCceUvNZxxvDFbYbu6cI

-- Dumped from database version 17.6
-- Dumped by pg_dump version 17.6

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET transaction_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

--
-- Name: carshop; Type: SCHEMA; Schema: -; Owner: -
--

CREATE SCHEMA carshop;


SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: car; Type: TABLE; Schema: carshop; Owner: -
--

CREATE TABLE carshop.car (
    id integer NOT NULL,
    type character varying(64) NOT NULL,
    brand character varying(64) NOT NULL,
    model character varying(64) NOT NULL,
    equipment character varying(64) NOT NULL,
    supplier_id integer NOT NULL,
    car_service_id integer
);


--
-- Name: car_id_seq; Type: SEQUENCE; Schema: carshop; Owner: -
--

CREATE SEQUENCE carshop.car_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: car_id_seq; Type: SEQUENCE OWNED BY; Schema: carshop; Owner: -
--

ALTER SEQUENCE carshop.car_id_seq OWNED BY carshop.car.id;


--
-- Name: car_service; Type: TABLE; Schema: carshop; Owner: -
--

CREATE TABLE carshop.car_service (
    id integer NOT NULL,
    recording_date date NOT NULL,
    recording_time time without time zone NOT NULL,
    sum_repair numeric(10,2) DEFAULT 0.0 NOT NULL,
    CONSTRAINT car_service_sum_repair_check CHECK ((sum_repair >= (0)::numeric))
);


--
-- Name: car_service_id_seq; Type: SEQUENCE; Schema: carshop; Owner: -
--

CREATE SEQUENCE carshop.car_service_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: car_service_id_seq; Type: SEQUENCE OWNED BY; Schema: carshop; Owner: -
--

ALTER SEQUENCE carshop.car_service_id_seq OWNED BY carshop.car_service.id;


--
-- Name: client; Type: TABLE; Schema: carshop; Owner: -
--

CREATE TABLE carshop.client (
    id integer NOT NULL,
    phone_number character varying(64) NOT NULL,
    full_name character varying(128) NOT NULL,
    passport_number character varying(64) NOT NULL,
    deal_id integer NOT NULL
);


--
-- Name: client-employee; Type: TABLE; Schema: carshop; Owner: -
--

CREATE TABLE carshop."client-employee" (
    client_id integer NOT NULL,
    employee_id integer NOT NULL
);


--
-- Name: client_id_seq; Type: SEQUENCE; Schema: carshop; Owner: -
--

CREATE SEQUENCE carshop.client_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: client_id_seq; Type: SEQUENCE OWNED BY; Schema: carshop; Owner: -
--

ALTER SEQUENCE carshop.client_id_seq OWNED BY carshop.client.id;


--
-- Name: deal; Type: TABLE; Schema: carshop; Owner: -
--

CREATE TABLE carshop.deal (
    id integer NOT NULL,
    date_deal date NOT NULL,
    discount numeric(5,2) DEFAULT 0.0 NOT NULL,
    sum_deal numeric(10,2) DEFAULT 0.0 NOT NULL,
    payment_id integer NOT NULL,
    CONSTRAINT deal_discount_check CHECK ((discount >= (0)::numeric)),
    CONSTRAINT deal_sum_deal_check CHECK ((sum_deal >= (0)::numeric))
);


--
-- Name: deal_id_seq; Type: SEQUENCE; Schema: carshop; Owner: -
--

CREATE SEQUENCE carshop.deal_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: deal_id_seq; Type: SEQUENCE OWNED BY; Schema: carshop; Owner: -
--

ALTER SEQUENCE carshop.deal_id_seq OWNED BY carshop.deal.id;


--
-- Name: employee; Type: TABLE; Schema: carshop; Owner: -
--

CREATE TABLE carshop.employee (
    id integer NOT NULL,
    full_name character varying(128) NOT NULL,
    salary numeric(10,2) DEFAULT 0.0 NOT NULL,
    passport_number character varying(64) NOT NULL,
    service_id integer,
    CONSTRAINT employee_salary_check CHECK ((salary >= (0)::numeric))
);


--
-- Name: employee_id_seq; Type: SEQUENCE; Schema: carshop; Owner: -
--

CREATE SEQUENCE carshop.employee_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: employee_id_seq; Type: SEQUENCE OWNED BY; Schema: carshop; Owner: -
--

ALTER SEQUENCE carshop.employee_id_seq OWNED BY carshop.employee.id;


--
-- Name: guarantee; Type: TABLE; Schema: carshop; Owner: -
--

CREATE TABLE carshop.guarantee (
    id integer NOT NULL,
    status boolean NOT NULL,
    end_date date NOT NULL,
    car_id integer NOT NULL,
    validity_period text DEFAULT '5 лет'::text NOT NULL
);


--
-- Name: guarantee_id_seq; Type: SEQUENCE; Schema: carshop; Owner: -
--

CREATE SEQUENCE carshop.guarantee_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: guarantee_id_seq; Type: SEQUENCE OWNED BY; Schema: carshop; Owner: -
--

ALTER SEQUENCE carshop.guarantee_id_seq OWNED BY carshop.guarantee.id;


--
-- Name: payment; Type: TABLE; Schema: carshop; Owner: -
--

CREATE TABLE carshop.payment (
    id integer NOT NULL,
    type_pay character varying(64) NOT NULL,
    currency character varying(16) NOT NULL,
    date_payment date NOT NULL
);


--
-- Name: payment_id_seq; Type: SEQUENCE; Schema: carshop; Owner: -
--

CREATE SEQUENCE carshop.payment_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: payment_id_seq; Type: SEQUENCE OWNED BY; Schema: carshop; Owner: -
--

ALTER SEQUENCE carshop.payment_id_seq OWNED BY carshop.payment.id;


--
-- Name: supplier; Type: TABLE; Schema: carshop; Owner: -
--

CREATE TABLE carshop.supplier (
    id integer NOT NULL,
    region character varying(128) NOT NULL,
    company_name character varying(128) NOT NULL,
    date_supplies date NOT NULL
);


--
-- Name: supplier_id_seq; Type: SEQUENCE; Schema: carshop; Owner: -
--

CREATE SEQUENCE carshop.supplier_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: supplier_id_seq; Type: SEQUENCE OWNED BY; Schema: carshop; Owner: -
--

ALTER SEQUENCE carshop.supplier_id_seq OWNED BY carshop.supplier.id;


--
-- Name: Тест; Type: TABLE; Schema: carshop; Owner: -
--

CREATE TABLE carshop."Тест" (
    "тест" integer
);


--
-- Name: car id; Type: DEFAULT; Schema: carshop; Owner: -
--

ALTER TABLE ONLY carshop.car ALTER COLUMN id SET DEFAULT nextval('carshop.car_id_seq'::regclass);


--
-- Name: car_service id; Type: DEFAULT; Schema: carshop; Owner: -
--

ALTER TABLE ONLY carshop.car_service ALTER COLUMN id SET DEFAULT nextval('carshop.car_service_id_seq'::regclass);


--
-- Name: client id; Type: DEFAULT; Schema: carshop; Owner: -
--

ALTER TABLE ONLY carshop.client ALTER COLUMN id SET DEFAULT nextval('carshop.client_id_seq'::regclass);


--
-- Name: deal id; Type: DEFAULT; Schema: carshop; Owner: -
--

ALTER TABLE ONLY carshop.deal ALTER COLUMN id SET DEFAULT nextval('carshop.deal_id_seq'::regclass);


--
-- Name: employee id; Type: DEFAULT; Schema: carshop; Owner: -
--

ALTER TABLE ONLY carshop.employee ALTER COLUMN id SET DEFAULT nextval('carshop.employee_id_seq'::regclass);


--
-- Name: guarantee id; Type: DEFAULT; Schema: carshop; Owner: -
--

ALTER TABLE ONLY carshop.guarantee ALTER COLUMN id SET DEFAULT nextval('carshop.guarantee_id_seq'::regclass);


--
-- Name: payment id; Type: DEFAULT; Schema: carshop; Owner: -
--

ALTER TABLE ONLY carshop.payment ALTER COLUMN id SET DEFAULT nextval('carshop.payment_id_seq'::regclass);


--
-- Name: supplier id; Type: DEFAULT; Schema: carshop; Owner: -
--

ALTER TABLE ONLY carshop.supplier ALTER COLUMN id SET DEFAULT nextval('carshop.supplier_id_seq'::regclass);


--
-- Data for Name: car; Type: TABLE DATA; Schema: carshop; Owner: -
--

COPY carshop.car (id, type, brand, model, equipment, supplier_id, car_service_id) FROM stdin;
4	Седан	Ferrari	488 GTB	Максимальная	21	10
5	Седан	Renault	Logan	Средняя	26	5
6	Кроссовер	Toyota	Land Cruiser	Максимальная	7	6
7	Седан	Mazda	6	Средняя	10	4
8	Кроссовер	Kia	Sportage	Базовая	11	2
9	Седан	BMW	3 Series	Средняя	3	3
10	Кроссовер	Mercedes-Benz	ML 350	Максимальная	2	1
11	Кроссовер	Toyota	RAV4	Средняя	7	1
12	Седан	Toyota	Camry	Максимальная	7	2
13	Кроссовер	Honda	CR-V	Средняя	8	3
15	Кроссовер	Nissan	X-Trail	Средняя	9	5
16	Кроссовер	Mazda	CX-5	Средняя	10	6
17	Седан	Mazda	6	Средняя	10	7
18	Кроссовер	Kia	Sportage	Средняя	11	8
19	Седан	Kia	Rio	Базовая	11	9
20	Кроссовер	Hyundai	Tucson	Средняя	12	10
21	Седан	Genesis	G80	Максимальная	13	1
22	Внедорожник	SsangYong	Rexton	Средняя	14	2
23	Внедорожник	Chevrolet	Tahoe	Максимальная	15	3
25	Седан	Tesla	Model 3	Максимальная	17	5
26	Седан	BMW	3 Series	Средняя	3	6
27	Внедорожник	BMW	X5	Максимальная	3	7
28	Седан	Audi	A4	Средняя	4	8
29	Кроссовер	Audi	Q5	Максимальная	4	9
30	Кроссовер	Porsche	Macan	Максимальная	5	10
31	Седан	Mercedes-Benz	C-Class	Средняя	2	1
33	Седан	Volkswagen	Passat	Средняя	6	3
34	Кроссовер	Volkswagen	Tiguan	Средняя	6	4
35	Кроссовер	Subaru	Forester	Средняя	1	5
71	Седан	Porshe	Caynne	Средняя	4	7
3	Седан	Geely	Emgrand	Базовая	31	8
2	Седан	Audi	A6	Базовая	4	7
24	уй	Ford	Focus	Средняя	16	4
434	Седан	BMW	A3	Полная	3	3
345	Седан	Ranault	Logan	Средняя	26	5
1221	цуцак	цйуацкм	уацмау	амав	12	2
211	акупук	укп	купук	уаииа	2	1
\.


--
-- Data for Name: car_service; Type: TABLE DATA; Schema: carshop; Owner: -
--

COPY carshop.car_service (id, recording_date, recording_time, sum_repair) FROM stdin;
1	2025-09-01	10:34:00	1100.00
2	2023-11-01	11:10:00	1500.00
3	2023-12-31	10:10:00	1000.00
4	2023-10-31	09:10:00	1200.00
5	2022-06-01	16:10:00	220.00
6	2025-12-25	14:24:00	230.00
7	2023-04-30	14:10:00	100.00
9	2021-03-15	12:12:00	300.00
8	2025-06-01	12:20:00	235.00
10	2020-01-01	09:20:00	1200.00
\.


--
-- Data for Name: client; Type: TABLE DATA; Schema: carshop; Owner: -
--

COPY carshop.client (id, phone_number, full_name, passport_number, deal_id) FROM stdin;
3	+375 25 890-12-34	Морозова Светлана Игоревна	OP8901234	8
4	+375 33 789-01-23	Федоров Сергей Иванович	MN7890123	7
5	+375 44 678-90-12	Попова Елена Николаевна	KL6789012	6
6	+375 29 567-89-01	Смирнов Денис Игоревич	IJ5678901	5
7	+375 25 456-78-90	Кузнецова Алена Игоревна	GH4567890	4
8	+375 33 345-67-89	Сидоров Антон Иванович	EF3456789	3
9	+375 44 234-56-78	Петрова Мария Сергеевна	CD2345678	2
10	+375 29 123-45-67	Иванов Иван Иванович	AB1234567	1
\.


--
-- Data for Name: client-employee; Type: TABLE DATA; Schema: carshop; Owner: -
--

COPY carshop."client-employee" (client_id, employee_id) FROM stdin;
3	3
4	4
5	5
6	6
7	7
8	8
9	9
10	10
\.


--
-- Data for Name: deal; Type: TABLE DATA; Schema: carshop; Owner: -
--

COPY carshop.deal (id, date_deal, discount, sum_deal, payment_id) FROM stdin;
1	2020-01-01	5.00	570000.00	10
3	2022-07-04	2.00	290000.00	8
4	2023-10-31	0.00	340000.00	7
5	2024-02-14	5.00	400000.00	6
6	2025-06-01	5.00	450000.00	5
7	2020-09-22	5.00	560000.00	4
8	2021-11-11	5.00	400000.00	3
2	2021-03-15	2.00	310000.00	9
\.


--
-- Data for Name: employee; Type: TABLE DATA; Schema: carshop; Owner: -
--

COPY carshop.employee (id, full_name, salary, passport_number, service_id) FROM stdin;
1	Егоров Игорь Валерьевич	1700.00	KL2345670	2
3	Романов Сергей Денисович	1900.00	GH9012345	1
4	Ларина Елена Олеговна	2700.00	EF6789012	4
5	Коваленко Сергей Николаевич	1800.00	CD3456789	3
6	Михайлов Михаил Иванович	2700.00	AB8765432	5
8	Тихонов Никита Сергеевич	1700.00	MN4567890	6
12	Иванова Мария Сергеевна	1950.00	BB2233445	7
20	Комарова Анна Викторовна	1750.00	JJ0011223	8
22	Медведева Оксана Романовна	1800.00	LL2233445	9
24	Алексеева Полина Игоревна	2050.00	NN4455667	9
26	Никитина Валерия Сергеевна	1850.00	PP6677889	8
27	Богданов Степан Михайлович	2000.00	QQ7788990	7
29	Захаров Тимофей Олегович	2250.00	SS9900112	6
31	Ершов Артём Дмитриевич	1850.00	UU1122334	5
33	Данилов Денис Сергеевич	2100.00	WW3344556	4
15	Васильев Артём Игоревич	1850.00	EE5566778	2
2	Филиппова Ольга ивановна	1700.00	IJ5678901	9
7	Громова Алена Сергеевна	2000.00	PQ2345678	4
9	Зайцева Дарья Ивановна	1850.00	ZT9876543	2
10	Соловьев Александр Иванович	1900.00	XY1234567	1
11	Кузнецов Андрей Викторович	1800.00	AA1122334	1
13	Петров Николай Андреевич	2050.00	CC3344556	3
14	Смирнова Алина Петровна	1750.00	DD4455667	4
16	Попова Татьяна Алексеевна	2000.00	FF6677889	6
17	Морозов Даниил Олегович	1900.00	GG7788990	7
18	Новикова Светлана Владимировна	2100.00	HH8899001	8
19	Фёдоров Павел Сергеевич	2200.00	II9900112	9
21	Яковлев Кирилл Николаевич	2300.00	KK1122334	1
23	Григорьев Максим Павлович	1950.00	MM3344556	3
25	Макаров Илья Артёмович	2150.00	OO5566778	5
28	Мартынова Дарья Андреевна	1900.00	RR8899001	8
30	Киселёва Екатерина Львовна	2050.00	TT0011223	10
32	Семёнова Вероника Николаевна	1950.00	VV2233445	2
34	Гаврилова Анастасия Павловна	2000.00	XX4455667	4
35	Руднев Александр Романович	2200.00	YY5566778	5
\.


--
-- Data for Name: guarantee; Type: TABLE DATA; Schema: carshop; Owner: -
--

COPY carshop.guarantee (id, status, end_date, car_id, validity_period) FROM stdin;
2	t	2026-03-15	2	5 лет
3	t	2027-07-04	3	5 лет
4	t	2028-10-31	4	5 лет
5	t	2029-02-14	5	5 лет
6	t	2030-06-01	6	5 лет
7	f	2025-09-22	7	5 лет
10	t	2030-12-25	10	5 лет
11	t	2031-05-24	11	5 лет
12	t	2027-09-22	12	5 лет
13	t	2028-03-20	13	5 лет
15	t	2027-09-17	15	5 лет
16	t	2027-05-08	16	5 лет
17	t	2030-10-30	17	5 лет
18	t	2028-09-27	18	5 лет
19	t	2027-09-04	19	5 лет
20	t	2031-05-17	20	5 лет
21	t	2030-08-28	21	5 лет
22	t	2030-09-20	22	5 лет
23	t	2028-03-05	23	5 лет
24	t	2027-06-12	24	5 лет
25	t	2031-08-02	25	5 лет
26	t	2029-10-18	26	5 лет
27	t	2030-11-11	27	5 лет
28	t	2030-05-02	28	5 лет
29	t	2029-08-25	29	5 лет
30	t	2028-11-07	30	5 лет
31	t	2029-10-19	31	5 лет
33	t	2030-06-28	33	5 лет
34	t	2031-02-19	34	5 лет
35	t	2031-09-05	35	5 лет
9	t	2028-04-30	9	5 лет
\.


--
-- Data for Name: payment; Type: TABLE DATA; Schema: carshop; Owner: -
--

COPY carshop.payment (id, type_pay, currency, date_payment) FROM stdin;
5	наличные	BYN	2025-06-01
7	карта	BYN	2023-10-31
8	наличные	BYN	2022-07-04
9	карта	BYN	2021-03-15
10	карта	BYN	2020-01-01
6	наличные	BYN	2024-02-14
4	наличные	BYN	2020-09-22
3	наличные	BYN	2021-11-11
\.


--
-- Data for Name: supplier; Type: TABLE DATA; Schema: carshop; Owner: -
--

COPY carshop.supplier (id, region, company_name, date_supplies) FROM stdin;
2	Германия	Mercedes-Benz Group AG	2021-04-02
3	Германия	Bayerische Motoren Werke AG	2021-12-09
4	Германия	AUDI AG	2020-01-15
6	Германия	Volkswagen AG	2019-08-16
7	Япония	Toyota Motor Corporation	2021-06-18
8	Япония	Honda Motor Co., Ltd.	2019-01-31
9	Япония	Nissan Motor Co., Ltd.	2021-01-30
10	Япония	Mazda Motor Corporation	2020-07-24
1	Япония	Subaru Corporation	2019-07-27
11	Южная Корея	Kia Corporation	2019-04-20
12	Южная Корея	Hyundai Motor Company	2019-03-01
13	Южная Корея	Hyundai Motor Company	2019-10-14
14	Южная Корея	SsangYong Motor Company	2021-09-20
15	США	General Motors Company	2019-05-05
16	Китай	Ford Motor Company	2020-04-16
17	Япония	Tesla, Inc.	2019-09-22
18	Южная Корея	Stellantis N.V.	2021-11-10
19	UK	Stellantis N.V.	2021-08-24
20	Canada	Stellantis N.V.	2019-01-19
21	США	Ferrari N.V.	2020-07-03
22	Германия	Automobili Lamborghini S.p.A.	2021-01-04
23	Франция	Maserati S.p.A.	2020-01-09
24	Италия	Stellantis N.V.	2019-01-10
25	Испания	Stellantis N.V.	2020-03-02
26	Китай	Renault S.A.	2021-12-27
27	Япония	Stellantis N.V.	2020-07-25
28	Южная Корея	Stellantis N.V.	2019-12-04
29	UK	Stellantis N.V.	2021-07-01
30	Canada	SEAT, S.A.	2019-07-06
31	США	Zhejiang Geely Holding Group Co., Ltd.	2019-09-21
32	Германия	BYD Company Limited	2020-01-06
33	Франция	Great Wall Motor Co., Ltd.	2019-05-03
34	Италия	Changan Automobile Co., Ltd.	2021-11-04
35	Испания	SAIC Motor Corporation Limited	2020-12-13
5	Азербайджан	Dr. Ing. h.c. F. Porsche AG	2021-07-18
\.


--
-- Data for Name: Тест; Type: TABLE DATA; Schema: carshop; Owner: -
--

COPY carshop."Тест" ("тест") FROM stdin;
123123
1111
\.


--
-- Name: car_id_seq; Type: SEQUENCE SET; Schema: carshop; Owner: -
--

SELECT pg_catalog.setval('carshop.car_id_seq', 71, true);


--
-- Name: car_service_id_seq; Type: SEQUENCE SET; Schema: carshop; Owner: -
--

SELECT pg_catalog.setval('carshop.car_service_id_seq', 46, true);


--
-- Name: client_id_seq; Type: SEQUENCE SET; Schema: carshop; Owner: -
--

SELECT pg_catalog.setval('carshop.client_id_seq', 45, true);


--
-- Name: deal_id_seq; Type: SEQUENCE SET; Schema: carshop; Owner: -
--

SELECT pg_catalog.setval('carshop.deal_id_seq', 45, true);


--
-- Name: employee_id_seq; Type: SEQUENCE SET; Schema: carshop; Owner: -
--

SELECT pg_catalog.setval('carshop.employee_id_seq', 70, true);


--
-- Name: guarantee_id_seq; Type: SEQUENCE SET; Schema: carshop; Owner: -
--

SELECT pg_catalog.setval('carshop.guarantee_id_seq', 114, true);


--
-- Name: payment_id_seq; Type: SEQUENCE SET; Schema: carshop; Owner: -
--

SELECT pg_catalog.setval('carshop.payment_id_seq', 47, true);


--
-- Name: supplier_id_seq; Type: SEQUENCE SET; Schema: carshop; Owner: -
--

SELECT pg_catalog.setval('carshop.supplier_id_seq', 45, true);


--
-- Name: car car_pkey; Type: CONSTRAINT; Schema: carshop; Owner: -
--

ALTER TABLE ONLY carshop.car
    ADD CONSTRAINT car_pkey PRIMARY KEY (id);


--
-- Name: car_service car_service_pkey; Type: CONSTRAINT; Schema: carshop; Owner: -
--

ALTER TABLE ONLY carshop.car_service
    ADD CONSTRAINT car_service_pkey PRIMARY KEY (id);


--
-- Name: client-employee client-employee_pkey; Type: CONSTRAINT; Schema: carshop; Owner: -
--

ALTER TABLE ONLY carshop."client-employee"
    ADD CONSTRAINT "client-employee_pkey" PRIMARY KEY (client_id, employee_id);


--
-- Name: client client_deal_id_key; Type: CONSTRAINT; Schema: carshop; Owner: -
--

ALTER TABLE ONLY carshop.client
    ADD CONSTRAINT client_deal_id_key UNIQUE (deal_id);


--
-- Name: client client_pkey; Type: CONSTRAINT; Schema: carshop; Owner: -
--

ALTER TABLE ONLY carshop.client
    ADD CONSTRAINT client_pkey PRIMARY KEY (id);


--
-- Name: deal deal_payment_id_key; Type: CONSTRAINT; Schema: carshop; Owner: -
--

ALTER TABLE ONLY carshop.deal
    ADD CONSTRAINT deal_payment_id_key UNIQUE (payment_id);


--
-- Name: deal deal_pkey; Type: CONSTRAINT; Schema: carshop; Owner: -
--

ALTER TABLE ONLY carshop.deal
    ADD CONSTRAINT deal_pkey PRIMARY KEY (id);


--
-- Name: employee employee_pkey; Type: CONSTRAINT; Schema: carshop; Owner: -
--

ALTER TABLE ONLY carshop.employee
    ADD CONSTRAINT employee_pkey PRIMARY KEY (id);


--
-- Name: guarantee guarantee_car_id_key; Type: CONSTRAINT; Schema: carshop; Owner: -
--

ALTER TABLE ONLY carshop.guarantee
    ADD CONSTRAINT guarantee_car_id_key UNIQUE (car_id);


--
-- Name: guarantee guarantee_pkey; Type: CONSTRAINT; Schema: carshop; Owner: -
--

ALTER TABLE ONLY carshop.guarantee
    ADD CONSTRAINT guarantee_pkey PRIMARY KEY (id);


--
-- Name: payment payment_pkey; Type: CONSTRAINT; Schema: carshop; Owner: -
--

ALTER TABLE ONLY carshop.payment
    ADD CONSTRAINT payment_pkey PRIMARY KEY (id);


--
-- Name: supplier supplier_pkey; Type: CONSTRAINT; Schema: carshop; Owner: -
--

ALTER TABLE ONLY carshop.supplier
    ADD CONSTRAINT supplier_pkey PRIMARY KEY (id);


--
-- Name: car fk_car_service; Type: FK CONSTRAINT; Schema: carshop; Owner: -
--

ALTER TABLE ONLY carshop.car
    ADD CONSTRAINT fk_car_service FOREIGN KEY (car_service_id) REFERENCES carshop.car_service(id) ON UPDATE CASCADE ON DELETE CASCADE;


--
-- Name: car fk_car_supplier; Type: FK CONSTRAINT; Schema: carshop; Owner: -
--

ALTER TABLE ONLY carshop.car
    ADD CONSTRAINT fk_car_supplier FOREIGN KEY (supplier_id) REFERENCES carshop.supplier(id) ON UPDATE CASCADE ON DELETE CASCADE;


--
-- Name: client fk_client_deal; Type: FK CONSTRAINT; Schema: carshop; Owner: -
--

ALTER TABLE ONLY carshop.client
    ADD CONSTRAINT fk_client_deal FOREIGN KEY (deal_id) REFERENCES carshop.deal(id) ON UPDATE CASCADE ON DELETE CASCADE;


--
-- Name: client-employee fk_clientemployee_client; Type: FK CONSTRAINT; Schema: carshop; Owner: -
--

ALTER TABLE ONLY carshop."client-employee"
    ADD CONSTRAINT fk_clientemployee_client FOREIGN KEY (client_id) REFERENCES carshop.client(id) ON UPDATE CASCADE ON DELETE CASCADE;


--
-- Name: client-employee fk_clientemployee_employee; Type: FK CONSTRAINT; Schema: carshop; Owner: -
--

ALTER TABLE ONLY carshop."client-employee"
    ADD CONSTRAINT fk_clientemployee_employee FOREIGN KEY (employee_id) REFERENCES carshop.employee(id) ON UPDATE CASCADE ON DELETE CASCADE;


--
-- Name: deal fk_deal_payment; Type: FK CONSTRAINT; Schema: carshop; Owner: -
--

ALTER TABLE ONLY carshop.deal
    ADD CONSTRAINT fk_deal_payment FOREIGN KEY (payment_id) REFERENCES carshop.payment(id) ON UPDATE CASCADE ON DELETE CASCADE;


--
-- Name: employee fk_employee_service; Type: FK CONSTRAINT; Schema: carshop; Owner: -
--

ALTER TABLE ONLY carshop.employee
    ADD CONSTRAINT fk_employee_service FOREIGN KEY (service_id) REFERENCES carshop.car_service(id) ON UPDATE CASCADE ON DELETE CASCADE;


--
-- Name: guarantee fk_guarantee_car; Type: FK CONSTRAINT; Schema: carshop; Owner: -
--

ALTER TABLE ONLY carshop.guarantee
    ADD CONSTRAINT fk_guarantee_car FOREIGN KEY (car_id) REFERENCES carshop.car(id) ON UPDATE CASCADE ON DELETE CASCADE;


--
-- PostgreSQL database dump complete
--

\unrestrict AkcaG5RVM5Na873zZSuOPVbPyTTZbnODRRIGElZQYZFQCceUvNZxxvDFbYbu6cI

