"""Made-up offers with the facts and results a careful human reader would expect.

DEV was used while writing the rules. HOLDOUT was written afterwards; report its first score, and if you
fix a rule because of it, move that offer to DEV and write a new one.
`facts` compares what was read. `results` compares finding codes. `decision` is the headline result.
"""

BIHAR = "B-3372/BIHAR/SOCIETY/1000+/5/9674/2020"

DEV = [
    dict(id="bangkok-marketing", decision="stop", text=f"""URGENT HIRING! Digital Marketing Executive in Bangkok, Thailand. Salary Rs 90,000 per month + free food.
No interview, direct joining. Skyline Horizon Overseas, RC No {BIHAR}
Processing fee Rs 45,000 + visa charges 12,000 pay by cash. Visa on arrival, work permit later.
Flight Delhi to Bangkok then car to Mae Sot, our team will take you across the border. At immigration say you are a tourist.""",
         facts=dict(country="Thailand", visa="tourist", fee_total=57000, licence=BIHAR, land_crossing=True, asks_to_hide_purpose=True),
         results=dict(agent="contradicted", visa="contradicted", fee="contradicted", payment="contradicted", route_risk="contradicted", hide="contradicted", role="warning")),
    dict(id="riyadh-nurse", decision="continue", text=f"""Bihar State Overseas Placement Bureau
Licence: {BIHAR}
Position: Staff Nurse
Location: Riyadh, Saudi Arabia
Salary: SAR 4,500 per month. Work visa and air ticket provided by employer. No service charges from candidates.
You will sign an employment contract. Contact bsopb-bih@gov.in""",
         facts=dict(country="Saudi Arabia", visa="work", fee_total=0, licence=BIHAR, job_title="Staff Nurse", land_crossing=False),
         results=dict(agent="verified", contact="verified", visa="unchecked")),
    dict(id="hindi-cambodia", decision="stop", text="""भाई कंबोडिया में डाटा एंट्री की नौकरी है, सैलरी 80 हजार महीना। टूरिस्ट वीज़ा पर जाना है।
60 हजार रुपये एडवांस नकद जमा करो। एयरपोर्ट पर बोलना घूमने जा रहे हैं। आज ही ओरिजिनल पासपोर्ट जमा करो।""",
         facts=dict(country="Cambodia", visa="tourist", fee_total=60000, asks_to_hide_purpose=True, asks_for_passport=True, pressure=True),
         results=dict(agent="unchecked", visa="contradicted", fee="contradicted", payment="contradicted", role="warning", hide="contradicted")),
    dict(id="dubai-electrician", decision="stop", text="""Electrician vacancy in Dubai, company Al Noor Contracting LLC. salary AED 1800. service charge 1.2 lakh total including ticket.
This is not a tourist visa, employment visa given.""",
         facts=dict(country="United Arab Emirates", visa="work", fee_total=120000, employer="Al Noor Contracting LLC", job_title="Electrician"),
         results=dict(fee="contradicted", visa="unchecked")),
    dict(id="impersonation", decision="ask", text="""Telangana Overseas Manpower Company Limited is hiring drivers for Kuwait. Work visa. Salary KWD 150.
Call only on WhatsApp +91 90000 11111. Email tomcom.hiring.desk@gmail.com""",
         facts=dict(country="Kuwait", visa="work", fee_total=None), results=dict(agent="verified", contact="warning")),
    dict(id="hinglish-laos", decision="stop", text="""Bhai Laos me customer support ka kaam hai Golden Triangle me. 70k per month salary. Visa free entry hai.
45k bhej do GPay pe aaj hi. Ghar pe mat batana ki job hai.""",
         facts=dict(country="Laos", visa="tourist", fee_total=45000, pressure=True, asks_to_hide_purpose=True),
         results=dict(visa="contradicted", fee="contradicted", payment="warning", role="warning")),
    dict(id="visa-fee-small", decision="ask", text="""Oman me cook ki zarurat hai, Muscat hotel. Employment visa. Salary 150 OMR per month. Medical charges Rs 6,000 candidate will pay. Contract will be given.""",
         facts=dict(country="Oman", visa="work", fee_total=6000, contract_mentioned=True), results=dict(fee="warning")),
    dict(id="vague", decision="not_enough", text="Hello sir, good job available in Malaysia. Very good salary. Reply if interested.",
         facts=dict(country="Malaysia", visa="", fee_total=None, agent_name="", pressure=False), results=dict(agent="unchecked", visa="unchecked")),
    dict(id="unknown-licence", decision="ask", text="""Sunbeam Coast Manpower, Licence No: B-9999/XYZ/PER/1000+/5/99999/2031. Welders for Doha, Qatar. Employment visa. No charges from candidate.""",
         facts=dict(country="Qatar", visa="work", fee_total=0, licence="B-9999/XYZ/PER/1000+/5/99999/2031"), results=dict(agent="warning")),
    dict(id="bad-cin", decision="stop", text="""Brightpath Global Careers. CIN: U74999ZZ2035PTC12. Warehouse helper, Warsaw Poland. Work permit provided. Service charge Rs 25,000 by bank transfer.""",
         facts=dict(country="Poland", visa="work", fee_total=25000, cin="U74999ZZ2035PTC12"), results=dict(cin="contradicted", fee="verified")),
    dict(id="switch-country", decision="stop", text="""Job location: Bangkok Thailand. Post: Chat support. Work visa after joining. Reach Bangkok airport, our driver will pick up and cross the border to Cambodia by car.""",
         facts=dict(country="Thailand", land_crossing=True), results=dict(route_country="contradicted", role="warning")),
    dict(id="passport-copy", decision="ask", text="""Caregivers wanted in Israel. Work visa. Send passport copy and photo on email. Goldenway Placement Services. No fee.""",
         facts=dict(country="Israel", visa="work", asks_for_passport=False, fee_total=0), results=dict(agent="warning")),
    # First holdout round, moved here after its misses were fixed.
    dict(id="r1-vietnam-typing", decision="stop", text="""Hi dear candidate, we have opening for typing job at Ho Chi Minh city Vietnam. Monthly 1000 USD. You come on visit visa then company change it. Registration 15,000/- and security 30,000/- total 45,000. Seats filling fast, confirm within 24 hours.""",
         facts=dict(country="Vietnam", visa="tourist", fee_total=45000, pressure=True, land_crossing=False), results=dict(visa="contradicted", fee="contradicted")),
    dict(id="r1-qatar-plumber", decision="ask", text="""Required for Qatar: Plumber 20 nos, basic QAR 1400 + food. Interview at Lucknow on 5 January. Employment visa and free ticket by company. Blue Dune Manpower Consultants. Original passport to be submitted at the time of interview.""",
         facts=dict(country="Qatar", visa="work", fee_total=None, asks_for_passport=True, land_crossing=False, agent_name="Blue Dune Manpower Consultants"), results=dict(agent="warning", passport="warning")),
    dict(id="r1-hindi-dubai", decision="stop", text="""दुबई में ड्राइवर की नौकरी। वेतन 45,000 रुपये प्रति माह। वर्क वीज़ा मिलेगा। कुल खर्च 1 लाख 10 हजार रुपये, फीस दो किस्तों में देनी है।""",
         facts=dict(country="United Arab Emirates", visa="work", fee_total=110000), results=dict(fee="contradicted")),
    dict(id="r1-myanmar-it", decision="stop", text="""Offer Letter. Dear Candidate, you are selected as Customer Service Representative. Work place: Yangon, Myanmar. Arrival: Bangkok. From Bangkok our staff will bring you to Mae Sot and then by boat to the office. Accommodation free.""",
         facts=dict(country="Myanmar", visa="", land_crossing=True, fee_total=None), results=dict(route_risk="contradicted", role="warning")),
    dict(id="r1-saudi-ok", decision="continue", text="""Telangana Overseas Manpower Company Limited (TOMCOM)
RC: B-0730/TEL/COM/1000+/5/9160/2015
Vacancy: Steel fixers for Dammam, KSA. SAR 1,600 plus accommodation.
Employment visa, air ticket from employer. No fee to be paid by the worker.
Website: https://tomcom.telangana.gov.in""",
         facts=dict(country="Saudi Arabia", visa="work", fee_total=0, licence="B-0730/TEL/COM/1000+/5/9160/2015"), results=dict(agent="verified", contact="verified")),
    dict(id="r1-canada-lmia", decision="stop", text="""Canada work permit 100% guaranteed. Farm workers and packers. Advance payment 2.5 lakhs, balance 5 lakhs after visa. Maple Route Immigration. Cash only at our office.""",
         facts=dict(country="Canada", visa="work", fee_total=750000), results=dict(fee="contradicted", payment="contradicted")),
    dict(id="r1-russia-helper", decision="ask", text="""Helpers needed in Moscow, Russia. Salary 60000 rupees per month. Work visa. Agent: Northern Star Recruiters. Pay only Rs 20,000 service charge after visa, receipt will be given. Urgent requirement.""",
         facts=dict(country="Russia", visa="work", fee_total=20000, pressure=True, agent_name="Northern Star Recruiters"), results=dict(fee="verified", agent="warning")),
    dict(id="r1-hinglish-thai", decision="stop", text="""Thailand jaana hai kya? Online gaming company me job, salary 1 lakh mahina, khana rehna free. Koi interview nahi. Tourist visa lagega, immigration wale puche to bolna ghumne aaye hai. Pehle 30 hazar do baaki wahan se kat jayega.""",
         facts=dict(country="Thailand", visa="tourist", fee_total=30000, asks_to_hide_purpose=True), results=dict(visa="contradicted", hide="contradicted", role="warning")),
    dict(id="r1-germany-nurse", decision="ask", text="""Registered nurses for Germany. Free German language training. Employment contract before departure. Working visa. Crestline Healthcare Recruitment. Apply at careers@crestlinehealthcare-recruit.example""",
         facts=dict(country="Germany", visa="work", fee_total=None, contract_mentioned=True), results=dict(agent="warning")),
    dict(id="r1-singapore-transit", decision="ask", text="""Security guard job, Singapore. Work permit approved. Flight Chennai to Kuala Lumpur, transit 3 hours, then flight to Singapore. Interview done online. Harbourline Staffing.""",
         facts=dict(country="Singapore", visa="work", land_crossing=False, fee_total=None), results=dict(route_country="warning", agent="warning")),
    # Second holdout round, moved here after its misses were fixed.
    dict(id="r2-kuwait-maid", decision="stop", text="""Housemaid wanted Kuwait. Salary 110 KWD. Visit visa first month then residency. Agent commission 70 thousand rupees. Ring Firoza madam 98000 12345.""",
         facts=dict(country="Kuwait", visa="tourist", fee_total=70000, phones=["9800012345"]), results=dict(visa="contradicted", fee="contradicted")),
    dict(id="r2-poland-packing", decision="stop", text="""Poland work permit, packing job, 900 euro salary. Total expense 3 lakh 50 thousand. First pay 50,000 then rest after permit. European Dreams Consultancy, Jalandhar.""",
         facts=dict(country="Poland", visa="work", fee_total=350000), results=dict(fee="contradicted", agent="warning")),
    dict(id="r2-hindi-malaysia", decision="ask", text="""मलेशिया की फैक्ट्री में हेल्पर चाहिए। वेतन 35 हजार रुपये महीना। वर्क परमिट मिलेगा। सर्विस चार्ज 25,000 रुपये, रसीद मिलेगी। एजेंसी: सूर्योदय ओवरसीज़""",
         facts=dict(country="Malaysia", visa="work", fee_total=25000), results=dict(fee="verified", agent="warning")),
    dict(id="r2-poipet-casino", decision="stop", text="""Need Hindi speaking staff for chat support, Poipet Cambodia. 800 USD + commission. Ticket our side. E-visa tourist type, no problem. Fly to Bangkok, we arrange taxi to border.""",
         facts=dict(country="Cambodia", visa="tourist", land_crossing=True, fee_total=None), results=dict(visa="contradicted", route_risk="contradicted", role="warning")),
    dict(id="r2-oman-driver", decision="ask", text="""Heavy driver, Muscat Oman. 180 rial. Company visa, two years contract. Interview 12 Jan at Kochi. Silver Palm Travels and Manpower. You have to pay only medical test fee 5,500 rupees.""",
         facts=dict(country="Oman", fee_total=5500, contract_mentioned=True), results=dict(fee="warning", agent="warning")),
    dict(id="r2-uk-carer", decision="stop", text="""UK care worker visa sponsorship available!! Pay £9000 for certificate of sponsorship, 50% advance. Guaranteed job in England. Hurry last 3 slots.""",
         facts=dict(country="United Kingdom", pressure=True), results=dict(fee="contradicted")),
    dict(id="r2-japan-ok", decision="ask", text="""Construction trainees for Japan. Employment visa, employer pays air ticket and training. No payment is taken from candidates at any stage. Written agreement in Hindi and Japanese. Lotus Bridge Overseas.""",
         facts=dict(country="Japan", visa="work", fee_total=0, contract_mentioned=True), results=dict(agent="warning")),
    dict(id="r2-bihar-fake-contact", decision="ask", text="""Bihar State Overseas Placement Bureau invites masons for Jeddah. Work visa. Send documents to bsopb.recruitment.cell@outlook.com or 70000 55555.""",
         facts=dict(country="Saudi Arabia", visa="work"), results=dict(agent="verified", contact="warning")),
]

HOLDOUT = [
    dict(id="h-bahrain-waiter", decision="stop", text="""Waiter job Bahrain, 5 star hotel. 140 BHD + tips. 2 year employment visa. Total charge 85000/- after visa copy. Cash accepted at Delhi office. Golden Wings Tours and Travels.""",
         facts=dict(country="Bahrain", visa="work", fee_total=85000, agent_name="Golden Wings Tours and Travels"), results=dict(fee="contradicted", payment="contradicted", agent="warning")),
    dict(id="h-phnompenh-hr", decision="stop", text="""Hey! I am Lily from HR dept. We need data entry operator in Phnom Penh. $900 monthly, company pays flight + hotel. You get visa on arrival, very easy. Can you fly this Friday?""",
         facts=dict(country="Cambodia", visa="tourist", fee_total=None), results=dict(visa="contradicted", role="warning", agent="unchecked")),
    dict(id="h-hindi-saudi", decision="stop", text="""सऊदी अरब, रियाद में प्लंबर चाहिए। वर्क वीज़ा। पैसा कुल 90 हजार लगेगा, टिकट आपका। पासपोर्ट ऑफिस में जमा करना होगा।""",
         facts=dict(country="Saudi Arabia", visa="work", fee_total=90000, asks_for_passport=True), results=dict(fee="contradicted", passport="warning")),
    dict(id="h-newzealand-farm", decision="ask", text="""New Zealand dairy farm assistants. Accredited employer work visa. 25 NZD per hour. Interview on video call. Placement by Green Fern Consultancy. We do not charge candidates.""",
         facts=dict(country="New Zealand", visa="work", fee_total=0, land_crossing=False), results=dict(agent="warning")),
    dict(id="h-iraq-mason", decision="ask", text="""Masons and carpenters for Iraq project. 450 USD monthly with food. Employment visa stamped. Service charges 30,000 + GST, official receipt. Contact Desert Rose Overseas Recruitment 99999 11111""",
         facts=dict(country="Iraq", visa="work", fee_total=30000, agent_name="Desert Rose Overseas Recruitment"), results=dict(fee="verified", agent="warning")),
    dict(id="h-crypto-mae-sai", decision="stop", text="""Hiring crypto customer service, office near Mae Sot Thailand, Indian team 40 people. Salary 1.2 lakh. Enter visa free 60 days and company extends. Don't tell immigration about work.""",
         facts=dict(country="Thailand", visa="tourist", fee_total=None, asks_to_hide_purpose=True), results=dict(visa="contradicted", hide="contradicted", route_risk="warning", role="warning")),
]
