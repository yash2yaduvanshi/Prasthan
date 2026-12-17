import type { Alarm, JourneyEvent, Lang, Report, Status } from "./api";

const en = {
  nav: { check: "Check an offer", journey: "Start a journey", help: "Get help" },
  home: {
    title: "Check a job abroad before you pay or fly",
    lead: "Paste the message you got. We compare it with government records and show you what doesn't match.",
    facts: (n: string, d: string): [string, string][] => [
      ["Agent licence", `Checked against ${n} active agents on the government list of ${d}`],
      ["Fees", "An agent may charge you at most ₹30,000 plus GST"],
      ["Visa and route", "We flag tourist visas and risky border crossings"],
      ["Your journey", "Check-ins tell your family if something goes wrong"],
    ],
  },
  form: {
    label: "Paste the job message",
    placeholder: "Paste the WhatsApp message, email or offer letter here",
    file: "Photo or PDF", fileAdded: "Remove file",
    submit: "Check this offer", busy: "Reading and checking…", photo: (p: number) => `Reading the photo… ${p}%`, photoFailed: "We couldn't read this photo. Try a clearer one, or paste the message.", heard: "Check that we heard you correctly, then press the button below.",
    privacy: "We don't save your offer. It is deleted as soon as the check ends.",
    drop: "Drop the file here", samples: "Try a made-up example",
    sampleNames: ["Marketing job in Bangkok", "Nurse job in Riyadh", "Message in Hindi"],
    empty: "Paste the message or add a file first.",
  },
  voice: {
    speak: { hi: "Speak in Hindi", en: "Speak in English" }, short: { hi: "Hindi", en: "English" }, asking: "Allow the microphone in your browser…",
    listening: { hi: "Listening. Speak in Hindi.", en: "Listening. Speak in English." }, hint: "The bar moves when we hear you. We turn your voice into text on our server and don't save it.",
    done: "Done speaking", cancel: "Cancel", reading: "Turning your voice into text…",
    silent: "The microphone is on, but no sound reached us. Check that it isn't muted and that the right microphone is selected.",
    noSpeech: "We couldn't make out any words. Speak closer to the microphone and try again.",
    notSetUp: "Voice isn't set up on this server yet. Run start.bat, or type the message.",
    problems: {
      blocked: "The microphone is blocked. Allow it in your browser's address bar, then try again.", missing: "No microphone was found. Connect one, or type the message.",
      busy: "Another app is using the microphone. Close it and try again.", insecure: "Voice needs a secure (https) address. Type the message instead.", failed: "The recording didn't work. Try again, or type the message.",
    },
  },
  agent: {
    title: "Only have an agent's name?", label: "Agent name or licence number", search: "Search", searching: "Searching…",
    none: "No agent on the list has this name or number. Agents who recruit for jobs abroad need a licence, so ask for the number.",
    phone: "Registered phone", email: "Registered email", licence: "Licence", closest: "Closest names on the official list",
  },
  report: {
    back: "Check another offer", says: "The offer says", source: "Source", checkedWith: (d: string) => `Agent list dated ${d}`,
    lamp: "Green never lights. No app can promise that an offer is safe.",
    signal: { stop: "Stop", ask: "Caution", continue: "Go carefully", not_enough: "Not enough to check" } as Record<Report["decision"], string>,
    moneyAsked: "Money asked", noFee: "No fee", found: "What we found", showAll: "Show all details", hideAll: "Hide details", correct: "Correct these details", close: "Close",
    groups: { contradicted: "Doesn't match", warning: "Needs an answer", unchecked: "Still to check", verified: "Matches the record" } as Record<Status, string>,
    askTitle: "Send these questions", askLead: "A real recruiter can answer all of them.", copy: "Copy", copied: "Copied", whatsapp: "Open in WhatsApp",
    readTitle: "What we read", readLead: "Fix anything we got wrong, then check again.", again: "Check again",
    text: "Show the text we read",
    journeyTitle: "Going anyway? Don't go alone", journeyLead: "Set up check-ins so your family knows at once if something goes wrong.", journeyCta: "Start a journey",
    complaintTitle: "Report it", complaintLead: "We write a complaint from this check. You read it, change it and send it yourself.", complaintCta: "Write a complaint",
  },
  claims: {
    agent_name: "Agent or agency", licence: "Licence number", employer: "Employer", job_title: "Job", country: "Country of the job",
    visa: "Visa", fee_total: "Money asked from you (₹)", route: "Places on the route", phones: "Phone numbers", emails: "Emails",
    visas: { "": "Not mentioned", tourist: "Tourist, visit or on arrival", work: "Work visa" }, none: "Not found", pick: "Choose a country",
  },
  complaint: {
    name: "Your name", phone: "Your phone", paid: "Money you already paid (₹), if any", on: "Date you paid", what: "What happened, in your words",
    write: "Write the complaint", writing: "Writing…", edit: "Read and edit", email: "Open in email", portal: "Report cybercrime online",
    money: "Already paid? Call 1930 now. Fast reporting gives the best chance of stopping the money.",
  },
  setup: {
    title: "Start a journey", lead: "Set this up together, on your family member's phone. The traveller checks in on the way. The family page raises an alarm if a check-in is missed, the route changes, or help is needed.",
    who: "Who is involved", traveller: "Traveller's name", travellerPhone: "Traveller's phone", family: "Family member's name", email: "Family member's email, for alerts",
    emailOff: "Email alerts are not switched on for this site. Keep the family page open to see alarms.",
    plan: "Planned stops", planLead: "List every country you expect to enter, including transit stops.", place: "City or town", country: "Country", date: "Date", addStop: "Add a stop", remove: "Remove",
    often: "Check in every", hours: (n: number) => `${n} hours`, minutes: (n: number) => (n === 1 ? "1 minute (demo)" : `${n} minutes (demo)`),
    pins: "Two PINs to remember", pin: "Normal PIN", pinHint: "Use this for every check-in.",
    helpPin: "Help PIN", helpHint: "Use this if you are in danger. The screen looks the same, but your family gets an alarm. Never write it down.",
    offer: "Job details for the family file", contact: "Agent's phone or email", create: "Create the journey", creating: "Creating…",
  },
  ready: {
    title: "Two links. Keep them apart", traveller: (n: string) => `For ${n}, the traveller`, travellerLead: "Send this one to the traveller's phone. Before they leave, open it once there and turn on live location.",
    family: (n: string) => `For ${n}, at home`, familyLead: "Keep this one on this phone. Never send it to the traveller, because it shows the help alarm.",
    open: "Open the family page", save: "Save both links now. We can't show them again.",
  },
  trip: {
    hello: (n: string) => `${n}'s trip`, next: "Next check-in by", last: "Last check-in", never: "No check-in yet", pin: "PIN", place: "Name of the place",
    note: "Note for your family", live: "Your live location goes with every check-in.", locate: "Turn on live location", located: "Live location is on", locating: "Finding your location…",
    noLocation: {
      blocked: "Location is blocked for this page. Open the site settings next to the web address, allow Location, then try again.",
      unavailable: "Your phone couldn't find its location. Turn on Location in the phone's settings or move near a window, then try again.",
      insecure: "Live location works only on a secure (https) address.",
    },
    retry: "Try again", without: "Check in without it", withoutEnd: "End trip without it", withoutNote: "The check-in will show that live location was missing.",
    end: "I have arrived and want to end this trip", submit: "Check in", submitEnd: "End trip", sending: "Sending…", done: "Checked in",
    doneLead: "Your family can see it now.", ended: "This trip has ended", endedLead: "You can close this page.", another: "Check in again",
    offline: "No connection. Try again when you have signal.", plan: "Planned stops",
  },
  family: {
    ok: (n: string) => `${n} is on track`, okLead: (t: string) => `Next check-in by ${t}.`, ended: (n: string) => `${n} has arrived`, endedLead: "The trip ended normally.",
    alarms: {
      help: (n: string) => [`${n} asked for help`, "They used the help PIN. Someone may be watching their phone. Don't mention this alarm in any call or message to them."],
      missed: (n: string) => [`${n} missed a check-in`, "Call them first. If you can't reach them, use the contacts below."],
      risk_place: (n: string, p?: string) => [`${n} is near ${p}`, "Indians taken by fake job networks have been held at or moved through this place. Contact the embassy now."],
      off_route: (n: string, p?: string) => [`${n} is in ${p}`, "This country is not in the plan. Ask why, and contact the embassy if the answer is not clear."],
      place_mismatch: (n: string, p?: string, live?: string) => ["The typed place doesn't match the phone", `${n} typed “${p}”, but the live location is: ${live}. Someone may be telling them what to write. Trust the live location.`],
      no_location: (n: string) => [`No live location from ${n}`, "The last check-in came without it, so a typed place may not be true. Go by the last live location in the file below, if there is one."],
      wrong_pin: (n: string) => [`Wrong PIN entered five times`, `Someone may be using ${n}'s phone.`],
    } as Record<Alarm["kind"], (n: string, p?: string, live?: string) => [string, string]>,
    now: "Do this now", steps: [
      "Call the 24-hour government helpline and the embassy numbers on this page.",
      "Give them this file: the last location, the agent and the job offer.",
      "Don't pay agents who offer to free or bring back your family member. The Indian Embassy in Bangkok warns against this.",
      "Report it at your local police station and keep the complaint number.",
    ],
    track: "Where they have been", events: { started: "Journey set up", checkin: "Checked in", help: "Help PIN used", ended: "Trip ended", wrong_pin: "Wrong PIN, five times" } as Record<JourneyEvent["kind"], string>,
    planned: "Planned", near: (p: string) => `Near ${p}`, border: (c: string) => `Near the border of ${c}`, map: "Open map", noPlace: "No location given", typed: (p: string) => `They typed: ${p}`, notLive: "No live location", accuracy: (km: number) => `accurate to about ${km} km`,
    file: "File for the embassy or police", print: "Print or save as PDF",
    fields: { traveller: "Traveller", phone: "Phone", job: "Job", employer: "Employer", agent: "Agent", licence: "Licence given", contact: "Agent's contact", visa: "Visa", last: "Last known place", live: "Last live location", open: "What did not match in the offer" },
    del: "Delete this journey", delLead: (d: string) => `Everything here is deleted automatically on ${d}.`, delSure: "Delete it for good? This can't be undone.", delYes: "Yes, delete", delNo: "Keep it", deleted: "The journey is deleted", updated: "Updates every 20 seconds",
  },
  help: {
    title: "Get help now", lead: "These are official numbers. Don't pay agents who offer a rescue. The Indian Embassy in Bangkok warns against this.", india: "Government helplines", abroad: "Indian embassy or consulate", choose: "Country you are in",
    phone: "Phone", mobile: "Emergency mobile", email: "Email", checked: (d: string) => `Checked on ${d}`,
    how: "How the check works", howLead: "Fixed rules compare the offer with the government's agent list, the emigration rules and embassy advisories. We show the source for each result. Being missing from the list does not prove fraud, and being on it does not prove this offer is real.",
  },
  common: { error: "Something went wrong. Try again.", offline: "No connection. Check your internet and try again.", loading: "Loading…", optional: "optional", lang: "हिन्दी", foot: "Prasthan is an independent student project. It is not a government service." },
};

const hi: typeof en = {
  nav: { check: "ऑफ़र जाँचें", journey: "यात्रा शुरू करें", help: "मदद लें" },
  home: {
    title: "विदेश की नौकरी जाँचें, फिर पैसे दें या उड़ान भरें",
    lead: "मिला हुआ मैसेज पेस्ट करें। हम उसे सरकारी रिकॉर्ड से मिलाकर बताते हैं कि क्या मेल नहीं खाता।",
    facts: (n, d) => [
      ["एजेंट का लाइसेंस", `${d} की सरकारी सूची के ${n} चालू एजेंटों से मिलान`],
      ["फ़ीस", "एजेंट ज़्यादा से ज़्यादा ₹30,000 + GST ले सकता है"],
      ["वीज़ा और रास्ता", "टूरिस्ट वीज़ा और ख़तरनाक सीमा वाले रास्ते पर चेतावनी"],
      ["आपकी यात्रा", "कुछ गड़बड़ हो तो चेक-इन से परिवार को पता चलता है"],
    ],
  },
  form: {
    label: "नौकरी का मैसेज यहाँ डालें", placeholder: "WhatsApp मैसेज, ईमेल या ऑफ़र लेटर यहाँ पेस्ट करें",
    file: "फ़ोटो या PDF", fileAdded: "फ़ाइल हटाएँ",
    submit: "यह ऑफ़र जाँचें", busy: "पढ़ और जाँच रहे हैं…", photo: (p) => `फ़ोटो पढ़ रहे हैं… ${p}%`, photoFailed: "यह फ़ोटो पढ़ी नहीं गई। साफ़ फ़ोटो जोड़ें या मैसेज पेस्ट करें।", heard: "देख लें कि हमने सही सुना, फिर नीचे का बटन दबाएँ।", privacy: "हम आपका ऑफ़र सेव नहीं करते। जाँच पूरी होते ही हट जाता है।",
    drop: "फ़ाइल यहाँ छोड़ें", samples: "बनाया हुआ उदाहरण आज़माएँ", sampleNames: ["बैंकॉक में मार्केटिंग", "रियाद में नर्स", "हिन्दी मैसेज"], empty: "पहले मैसेज पेस्ट करें या फ़ाइल जोड़ें।",
  },
  voice: {
    speak: { hi: "हिन्दी में बोलें", en: "अंग्रेज़ी में बोलें" }, short: { hi: "हिन्दी", en: "अंग्रेज़ी" }, asking: "ब्राउज़र में माइक्रोफ़ोन की अनुमति दें…",
    listening: { hi: "सुन रहे हैं। हिन्दी में बोलें।", en: "सुन रहे हैं। अंग्रेज़ी में बोलें।" }, hint: "आवाज़ आने पर पट्टी हिलती है। हम आवाज़ को अपने सर्वर पर टेक्स्ट में बदलते हैं और सेव नहीं करते।",
    done: "बोल चुके", cancel: "रद्द करें", reading: "आवाज़ को टेक्स्ट में बदल रहे हैं…",
    silent: "माइक्रोफ़ोन चालू है, पर आवाज़ नहीं आई। देखें कि वह म्यूट न हो और सही माइक्रोफ़ोन चुना हो।",
    noSpeech: "शब्द समझ नहीं आए। माइक्रोफ़ोन के पास बोलें और फिर कोशिश करें।",
    notSetUp: "इस सर्वर पर आवाज़ की सुविधा अभी चालू नहीं है। start.bat चलाएँ या मैसेज टाइप करें।",
    problems: {
      blocked: "माइक्रोफ़ोन बंद है। ब्राउज़र के एड्रेस बार में अनुमति दें, फिर कोशिश करें।", missing: "माइक्रोफ़ोन नहीं मिला। उसे जोड़ें या मैसेज टाइप करें।",
      busy: "कोई दूसरा ऐप माइक्रोफ़ोन इस्तेमाल कर रहा है। उसे बंद करके फिर कोशिश करें।", insecure: "आवाज़ के लिए सुरक्षित (https) पता चाहिए। मैसेज टाइप करें।", failed: "रिकॉर्डिंग नहीं हो पाई। फिर कोशिश करें या मैसेज टाइप करें।",
    },
  },
  agent: {
    title: "सिर्फ़ एजेंट का नाम पता है?", label: "एजेंट का नाम या लाइसेंस नंबर", search: "खोजें", searching: "खोज रहे हैं…",
    none: "इस नाम या नंबर का कोई एजेंट सूची में नहीं है। विदेश में नौकरी दिलाने वाले एजेंट को लाइसेंस चाहिए, इसलिए नंबर माँगें।",
    phone: "दर्ज फ़ोन", email: "दर्ज ईमेल", licence: "लाइसेंस", closest: "सरकारी सूची में सबसे मिलते-जुलते नाम",
  },
  report: {
    back: "दूसरा ऑफ़र जाँचें", says: "ऑफ़र में लिखा है", source: "स्रोत", checkedWith: (d) => `${d} की एजेंट सूची`,
    lamp: "हरी बत्ती कभी नहीं जलती। कोई ऐप वादा नहीं कर सकता कि ऑफ़र सुरक्षित है।",
    signal: { stop: "रुकें", ask: "सावधान", continue: "सँभलकर बढ़ें", not_enough: "जानकारी कम है" },
    moneyAsked: "माँगे गए पैसे", noFee: "कोई फ़ीस नहीं", found: "हमें क्या मिला", showAll: "पूरी जानकारी दिखाएँ", hideAll: "जानकारी छिपाएँ", correct: "यह जानकारी ठीक करें", close: "बंद करें",
    groups: { contradicted: "मेल नहीं खाता", warning: "जवाब चाहिए", unchecked: "जाँचना बाक़ी", verified: "रिकॉर्ड से मिलता है" },
    askTitle: "ये सवाल भेजें", askLead: "असली भर्ती करने वाला इन सबका जवाब दे सकता है।", copy: "कॉपी करें", copied: "कॉपी हो गया", whatsapp: "WhatsApp में खोलें",
    readTitle: "हमने क्या पढ़ा", readLead: "कुछ ग़लत हो तो ठीक करें, फिर दोबारा जाँचें।", again: "दोबारा जाँचें", text: "पढ़ा हुआ टेक्स्ट देखें",
    journeyTitle: "फिर भी जा रहे हैं? अकेले न जाएँ", journeyLead: "चेक-इन तय करें, ताकि कुछ गड़बड़ हो तो परिवार को तुरंत पता चले।", journeyCta: "यात्रा शुरू करें",
    complaintTitle: "शिकायत करें", complaintLead: "हम इस जाँच से शिकायत लिखते हैं। आप पढ़ें, बदलें और ख़ुद भेजें।", complaintCta: "शिकायत लिखें",
  },
  claims: {
    agent_name: "एजेंट या एजेंसी", licence: "लाइसेंस नंबर", employer: "नियोक्ता", job_title: "नौकरी", country: "नौकरी का देश", visa: "वीज़ा",
    fee_total: "आपसे माँगे गए पैसे (₹)", route: "रास्ते की जगहें", phones: "फ़ोन नंबर", emails: "ईमेल",
    visas: { "": "नहीं लिखा", tourist: "टूरिस्ट, विज़िट या ऑन अराइवल", work: "वर्क वीज़ा" }, none: "नहीं मिला", pick: "देश चुनें",
  },
  complaint: {
    name: "आपका नाम", phone: "आपका फ़ोन", paid: "जो पैसे दे चुके हैं (₹), अगर दिए हों", on: "पैसे देने की तारीख़", what: "क्या हुआ, अपने शब्दों में",
    write: "शिकायत लिखें", writing: "लिख रहे हैं…", edit: "पढ़ें और बदलें", email: "ईमेल में खोलें", portal: "साइबर अपराध की ऑनलाइन शिकायत",
    money: "पैसे दे चुके हैं? अभी 1930 पर फ़ोन करें। जल्दी बताने से पैसे रुकने की संभावना सबसे ज़्यादा है।",
  },
  setup: {
    title: "यात्रा शुरू करें", lead: "इसे परिवार के सदस्य के फ़ोन पर साथ बैठकर भरें। यात्री रास्ते में चेक-इन करता है। चेक-इन छूटने, रास्ता बदलने या मदद चाहिए होने पर परिवार के पेज पर अलार्म आता है।",
    who: "कौन-कौन है", traveller: "यात्री का नाम", travellerPhone: "यात्री का फ़ोन", family: "परिवार के सदस्य का नाम", email: "परिवार के सदस्य का ईमेल, अलर्ट के लिए",
    emailOff: "इस साइट पर ईमेल अलर्ट चालू नहीं हैं। अलार्म देखने के लिए परिवार का पेज खुला रखें।",
    plan: "तय पड़ाव", planLead: "हर वह देश लिखें जहाँ आप जाएँगे, ट्रांज़िट भी।", place: "शहर", country: "देश", date: "तारीख़", addStop: "पड़ाव जोड़ें", remove: "हटाएँ",
    often: "कितनी देर में चेक-इन", hours: (n) => `${n} घंटे`, minutes: (n) => `${n} मिनट (डेमो)`,
    pins: "याद रखने के लिए दो PIN", pin: "सामान्य PIN", pinHint: "हर चेक-इन में यही डालें।", helpPin: "मदद PIN",
    helpHint: "ख़तरे में यह डालें। स्क्रीन वैसी ही दिखेगी, पर परिवार को अलार्म मिलेगा। इसे कहीं न लिखें।",
    offer: "परिवार की फ़ाइल के लिए नौकरी की जानकारी", contact: "एजेंट का फ़ोन या ईमेल", create: "यात्रा बनाएँ", creating: "बना रहे हैं…",
  },
  ready: {
    title: "दो लिंक। इन्हें अलग रखें", traveller: (n) => `यात्री ${n} के लिए`, travellerLead: "यह लिंक यात्री के फ़ोन पर भेजें। जाने से पहले इसे एक बार खोलकर लाइव लोकेशन चालू करें।",
    family: (n) => `घर पर ${n} के लिए`, familyLead: "यह लिंक इसी फ़ोन पर रखें। यात्री को कभी न भेजें, क्योंकि इसमें मदद का अलार्म दिखता है।",
    open: "परिवार का पेज खोलें", save: "दोनों लिंक अभी सेव करें। ये दोबारा नहीं दिखेंगे।",
  },
  trip: {
    hello: (n) => `${n} की यात्रा`, next: "अगला चेक-इन इस समय तक", last: "पिछला चेक-इन", never: "अभी कोई चेक-इन नहीं", pin: "PIN", place: "जगह का नाम",
    note: "परिवार के लिए संदेश", live: "हर चेक-इन के साथ आपकी लाइव लोकेशन जाती है।", locate: "लाइव लोकेशन चालू करें", located: "लाइव लोकेशन चालू है", locating: "लोकेशन खोज रहे हैं…",
    noLocation: {
      blocked: "इस पेज के लिए लोकेशन बंद है। वेब पते के पास साइट सेटिंग खोलें, Location की अनुमति दें, फिर कोशिश करें।",
      unavailable: "फ़ोन को अपनी लोकेशन नहीं मिली। फ़ोन की सेटिंग में Location चालू करें या खिड़की के पास जाएँ, फिर कोशिश करें।",
      insecure: "लाइव लोकेशन सिर्फ़ सुरक्षित (https) पते पर चलती है।",
    },
    retry: "फिर कोशिश करें", without: "इसके बिना चेक-इन करें", withoutEnd: "इसके बिना यात्रा समाप्त करें", withoutNote: "चेक-इन में दिखेगा कि लाइव लोकेशन नहीं थी।",
    end: "मैं पहुँच गया/गई, यह यात्रा समाप्त करें", submit: "चेक-इन करें", submitEnd: "यात्रा समाप्त करें", sending: "भेज रहे हैं…", done: "चेक-इन हो गया",
    doneLead: "आपका परिवार इसे देख सकता है।", ended: "यह यात्रा समाप्त हो गई", endedLead: "आप यह पेज बंद कर सकते हैं।", another: "फिर चेक-इन करें",
    offline: "कनेक्शन नहीं है। सिग्नल आने पर फिर कोशिश करें।", plan: "तय पड़ाव",
  },
  family: {
    ok: (n) => `${n} की यात्रा ठीक चल रही है`, okLead: (t) => `अगला चेक-इन ${t} तक।`, ended: (n) => `${n} पहुँच गए`, endedLead: "यात्रा सामान्य रूप से पूरी हुई।",
    alarms: {
      help: (n) => [`${n} ने मदद माँगी है`, "उन्होंने मदद PIN डाला है। कोई उनका फ़ोन देख रहा हो सकता है। कॉल या मैसेज में इस अलार्म का ज़िक्र न करें।"],
      missed: (n) => [`${n} का चेक-इन छूट गया`, "पहले उन्हें फ़ोन करें। बात न हो तो नीचे दिए नंबरों पर संपर्क करें।"],
      risk_place: (n, p) => [`${n} ${p} के पास हैं`, "नकली नौकरी वाले गिरोहों ने भारतीयों को यहाँ रखा है या यहाँ से ले गए हैं। अभी दूतावास से संपर्क करें।"],
      off_route: (n, p) => [`${n} ${p} में हैं`, "यह देश योजना में नहीं है। वजह पूछें, और जवाब साफ़ न हो तो दूतावास से संपर्क करें।"],
      place_mismatch: (n, p, live) => ["लिखी हुई जगह फ़ोन की लोकेशन से नहीं मिलती", `${n} ने “${p}” लिखा, पर लाइव लोकेशन यह है: ${live}। हो सकता है कोई उनसे यह लिखवा रहा हो। लाइव लोकेशन पर भरोसा करें।`],
      no_location: (n) => [`${n} की लाइव लोकेशन नहीं मिली`, "पिछला चेक-इन इसके बिना आया, इसलिए लिखी हुई जगह ग़लत हो सकती है। नीचे फ़ाइल में आख़िरी लाइव लोकेशन हो तो उसी पर भरोसा करें।"],
      wrong_pin: (n) => ["पाँच बार ग़लत PIN डाला गया", `${n} का फ़ोन कोई और इस्तेमाल कर रहा हो सकता है।`],
    },
    now: "अभी यह करें", steps: [
      "24 घंटे की सरकारी हेल्पलाइन और इस पेज पर दिए दूतावास के नंबरों पर फ़ोन करें।",
      "उन्हें यह फ़ाइल दें: आख़िरी लोकेशन, एजेंट और नौकरी का ऑफ़र।",
      "जो एजेंट पैसे लेकर छुड़ाने या वापस लाने की बात करे, उसे पैसे न दें। बैंकॉक के भारतीय दूतावास ने इसकी चेतावनी दी है।",
      "अपने थाने में रिपोर्ट करें और शिकायत नंबर सँभालकर रखें।",
    ],
    track: "अब तक कहाँ-कहाँ", events: { started: "यात्रा बनाई गई", checkin: "चेक-इन किया", help: "मदद PIN डाला", ended: "यात्रा समाप्त", wrong_pin: "पाँच बार ग़लत PIN" },
    planned: "तय", near: (p) => `${p} के पास`, border: (c) => `${c} की सीमा के पास`, map: "नक्शा खोलें", noPlace: "जगह नहीं बताई", typed: (p) => `उन्होंने लिखा: ${p}`, notLive: "लाइव लोकेशन नहीं", accuracy: (km) => `लगभग ${km} किमी तक सही`,
    file: "दूतावास या पुलिस के लिए फ़ाइल", print: "प्रिंट करें या PDF सेव करें",
    fields: { traveller: "यात्री", phone: "फ़ोन", job: "नौकरी", employer: "नियोक्ता", agent: "एजेंट", licence: "दिया गया लाइसेंस", contact: "एजेंट का संपर्क", visa: "वीज़ा", last: "आख़िरी जगह", live: "आख़िरी लाइव लोकेशन", open: "ऑफ़र में जो मेल नहीं खाया" },
    del: "यह यात्रा हटाएँ", delLead: (d) => `यहाँ की सारी जानकारी ${d} को अपने आप हट जाएगी।`, delSure: "हमेशा के लिए हटाएँ? इसे वापस नहीं लाया जा सकता।", delYes: "हाँ, हटाएँ", delNo: "रहने दें", deleted: "यात्रा हटा दी गई", updated: "हर 20 सेकंड में अपडेट",
  },
  help: {
    title: "अभी मदद लें", lead: "ये सरकारी नंबर हैं। छुड़ाने के नाम पर एजेंट को पैसे न दें। बैंकॉक के भारतीय दूतावास ने इसकी चेतावनी दी है।", india: "सरकारी हेल्पलाइन", abroad: "भारतीय दूतावास या वाणिज्य दूतावास", choose: "आप किस देश में हैं",
    phone: "फ़ोन", mobile: "आपातकालीन मोबाइल", email: "ईमेल", checked: (d) => `${d} को जाँचा गया`,
    how: "जाँच कैसे होती है", howLead: "तय नियम ऑफ़र को सरकार की एजेंट सूची, उत्प्रवास नियमों और दूतावास की चेतावनियों से मिलाते हैं। हर नतीजे का स्रोत दिखाया जाता है। सूची में न होना धोखे का सबूत नहीं है, और सूची में होना यह साबित नहीं करता कि ऑफ़र असली है।",
  },
  common: { error: "कुछ गड़बड़ हुई। फिर कोशिश करें।", offline: "कनेक्शन नहीं है। इंटरनेट जाँचें और फिर कोशिश करें।", loading: "लोड हो रहा है…", optional: "ज़रूरी नहीं", lang: "English", foot: "प्रस्थान एक स्वतंत्र छात्र प्रोजेक्ट है। यह सरकारी सेवा नहीं है।" },
};

export const strings: Record<Lang, typeof en> = { en, hi };
export type Strings = typeof en;

/** Made-up offers. The licence number in the first one is a government agency's, to show the mismatch. */
export const SAMPLES = [
  `URGENT HIRING! Digital Marketing Executive in Bangkok, Thailand
Salary Rs 90,000 per month + free food and stay
No interview, direct joining. Only 5 seats left
Skyline Horizon Overseas, RC No B-3372/BIHAR/SOCIETY/1000+/5/9674/2020
Processing fee Rs 45,000 + visa charges Rs 12,000, pay by cash
Visa on arrival, work permit later
Flight Delhi to Bangkok, then car to Mae Sot. Our team will take you across the border
At immigration say you are a tourist
hr.skylinehorizon@gmail.com`,
  `Bihar State Overseas Placement Bureau
Licence: B-3372/BIHAR/SOCIETY/1000+/5/9674/2020
Position: Staff Nurse
Location: Riyadh, Saudi Arabia
Salary: SAR 4,500 per month
Work visa and air ticket provided by the employer. No service charges from candidates.
You will sign an employment contract before departure.
Contact: bsopb-bih@gov.in`,
  `भाई कंबोडिया में डाटा एंट्री की नौकरी है, सैलरी 80 हजार महीना।
टूरिस्ट वीज़ा पर जाना है, वहाँ बदल जाएगा।
60 हजार रुपये एडवांस नकद जमा करो।
एयरपोर्ट पर बोलना घूमने जा रहे हैं।
आज ही ओरिजिनल पासपोर्ट जमा करो, सीट कम हैं।`,
];
