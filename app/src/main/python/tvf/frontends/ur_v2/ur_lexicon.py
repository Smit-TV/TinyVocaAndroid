"""Urdu pronunciations that eSpeak NG gets wrong, in its own notation ("_" between phonemes, ˈ on the stressed vowel, "+" between words)."""
import os
import re

LEXICON = {     # each one was better heard than eSpeak's version in 10 sentences x 2 voices, and is the standard pronunciation
    "قوم": "q_ˈɔː_m", "چاہیے": "c_ˈaː_h_ɪ_j_eː", "تحفہ": "t_ˈoː_h_f_aː", "توانائی": "t_ə_ʋ_aː_n_ˈaː_iː",
    "ناقابل": "n_aː_q_ˈaː_b_ɪ_l", "شیئر": "ʃ_ˈeː_ə_r", "منہ": "m_ˈũː_h", "فکشن": "f_ˈɪ_k_ʃ_ə_n",
    "وہیں": "ʋ_ˈə_h_ĩː", "واقعہ": "ʋ_ˈaː_q_ɪ_aː", "صبح": "s_ˈʊ_b_ə_h", "برعظیم": "b_ˌə_r_r_eː_ə_z_ˈiː_m",
    "گرفتار": "ɡ_ɪ_r_ɪ_f_t_ˈaː_r", "وصولی": "ʋ_ʊ_s_ˈuː_l_iː",
}
_NASAL = {"aː": "ãː", "a": "ãː", "eː": "ẽː", "e": "ẽː", "ɛ": "ẽː", "oː": "õː", "o": "õː", "iː": "ĩː", "i": "ĩː", "uː": "ũː", "u": "ũː"}


def nasal_ending(word, ipa):
    """A written ں is a nasal vowel, not an n: eSpeak reads پاؤں as paːoːn."""
    if not word.endswith("ں") or not ipa.endswith("_n"):
        return ipa
    head, _, vowel = ipa[:-2].rpartition("_")
    mark = "ˈ" if "ˈ" in vowel else "ˌ" if "ˌ" in vowel else ""
    nasal = _NASAL.get(vowel.replace("ˈ", "").replace("ˌ", ""))
    return ipa if nasal is None else (head + "_" if head else "") + mark + nasal
