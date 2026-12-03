import os
import time
import uuid
import random
import threading
import itertools
from collections import Counter
import joblib
import numpy as np
import pandas as pd
import streamlit as st

# ==============================================================================
# CONFIGURATION CONSTANTS
# ==============================================================================
TURN_TIMEOUT_SECONDS = 60  # 1-minute turn clock for every player
BOT_MIN_DELAY_SEC = 3.0    # Realistic 3-4s bot thinking delay
BOT_MAX_DELAY_SEC = 4.0

# ==============================================================================
# STREAMLIT PAGE CONFIGURATION (Full Landscape Mode)
# ==============================================================================
st.set_page_config(
    page_title="Texas Hold'em AI Championship",
    page_icon="♠️",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ==============================================================================
# PROFESSIONAL LANDSCAPE CASINO CSS STYLING
# ==============================================================================
POKER_CSS = """
<style>
/* App Dark Casino Theme */
.stApp {
    background: radial-gradient(circle at 50% 18%, #132232 0%, #070d13 100%);
    color: #f8fafc;
    font-family: 'Inter', 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
}

/* Full-width landscape container */
.block-container {
    padding-top: 0.45rem !important;
    padding-bottom: 0.6rem !important;
    padding-left: 0.9rem !important;
    padding-right: 0.9rem !important;
    max-width: 100% !important;
}

/* Hide default Streamlit chrome for clean pro table view */
[data-testid="stException"],
[data-testid="stStatusWidget"],
.stAppDeployButton,
header[data-testid="stHeader"],
footer {
    display: none !important;
}

/* Eliminate Streamlit 1s fragment rerun dimming / fade flicker */
[data-stale="true"],
[data-testid="stElementContainer"],
[data-testid="stElementContainer"][data-stale="true"],
[data-testid="stVerticalBlock"],
[data-testid="stHorizontalBlock"],
.element-container,
.stElementContainer {
    opacity: 1 !important;
    transition: none !important;
}

/* Compact Top Bar */
.top-header-strip {
    display: flex;
    align-items: center;
    justify-content: space-between;
    background: rgba(12, 20, 30, 0.92);
    border: 1px solid #26384d;
    border-radius: 10px;
    padding: 6px 14px;
    margin-bottom: 8px;
    font-size: 13px;
    box-shadow: 0 4px 14px rgba(0, 0, 0, 0.45);
    flex-wrap: wrap;
    gap: 8px;
}
.stage-pill {
    background: linear-gradient(135deg, #1e3a5f, #0f2540);
    border: 1px solid #38bdf8;
    color: #7dd3fc;
    font-weight: 800;
    padding: 2px 12px;
    border-radius: 20px;
    font-size: 12px;
    letter-spacing: 1px;
    text-transform: uppercase;
}
.stage-pill-showdown {
    background: linear-gradient(135deg, #78350f, #451a03);
    border-color: #fbbf24;
    color: #fde68a;
}

/* Landscape Casino Felt Oval Table */
.felt-table {
    background: radial-gradient(ellipse at 50% 48%, #1a8f56 0%, #0f5f39 62%, #093b23 100%);
    border: 13px solid #3f210d;
    border-radius: 170px;
    box-shadow:
        inset 0 0 60px rgba(0, 0, 0, 0.85),
        inset 0 0 10px rgba(255, 215, 0, 0.15),
        0 14px 36px rgba(0, 0, 0, 0.92);
    padding: 16px 18px;
    margin: 2px auto 10px auto;
    position: relative;
    width: 100%;
    box-sizing: border-box;
}

/* Subtle gold casino table rail line */
.felt-table::before {
    content: "";
    position: absolute;
    top: 10px; left: 10px; right: 10px; bottom: 10px;
    border: 1.5px dashed rgba(255, 215, 0, 0.35);
    border-radius: 155px;
    pointer-events: none;
}

/* Center Arena: Pot, Community Cards, Center Action Announcement */
.center-arena {
    text-align: center;
    padding: 4px 6px;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 8px;
}

.pot-chip-pill {
    background: linear-gradient(180deg, #ffe066 0%, #d4af37 55%, #8f6314 100%);
    color: #0b1015;
    font-weight: 900;
    font-size: 16px;
    padding: 4px 18px;
    border-radius: 999px;
    display: inline-block;
    box-shadow: 0 4px 14px rgba(255, 215, 0, 0.45);
    border: 2px solid #fffbeb;
    letter-spacing: 0.6px;
}

.bet-level-tag {
    display: inline-block;
    background: rgba(0, 0, 0, 0.45);
    border: 1px solid rgba(255, 255, 255, 0.22);
    color: #e2e8f0;
    font-size: 11px;
    font-weight: 700;
    padding: 2px 10px;
    border-radius: 12px;
    margin-left: 6px;
    vertical-align: middle;
}

/* Center-of-Screen Action Announcement Banner */
.center-action-banner {
    background: rgba(8, 15, 24, 0.9);
    backdrop-filter: blur(6px);
    border: 2px solid #fbbf24;
    border-radius: 14px;
    padding: 7px 18px;
    min-width: 260px;
    max-width: 96%;
    box-shadow: 0 6px 20px rgba(0, 0, 0, 0.7), 0 0 14px rgba(251, 191, 36, 0.28);
    text-align: center;
    margin-top: 2px;
}
.banner-fold { border-color: #ef4444 !important; box-shadow: 0 6px 20px rgba(0,0,0,0.7), 0 0 14px rgba(239,68,68,0.35) !important; }
.banner-call { border-color: #22c55e !important; box-shadow: 0 6px 20px rgba(0,0,0,0.7), 0 0 14px rgba(34,197,94,0.35) !important; }
.banner-raise { border-color: #f59e0b !important; box-shadow: 0 6px 20px rgba(0,0,0,0.7), 0 0 16px rgba(245,158,11,0.45) !important; }
.banner-win { border-color: #ffd700 !important; background: linear-gradient(135deg, rgba(45, 32, 6, 0.95), rgba(15, 23, 42, 0.95)) !important; box-shadow: 0 0 22px rgba(255, 215, 0, 0.55) !important; }
.banner-info { border-color: #38bdf8 !important; }

.center-action-main {
    font-size: 15px;
    font-weight: 900;
    color: #ffffff;
    letter-spacing: 0.3px;
}
.center-action-sub {
    font-size: 11px;
    color: #94a3b8;
    margin-top: 2px;
}

/* Playing Cards */
.poker-card {
    display: inline-block;
    width: 52px;
    height: 76px;
    background: #ffffff;
    border-radius: 6px;
    box-shadow: 0 4px 10px rgba(0, 0, 0, 0.55);
    border: 1px solid #cbd5e1;
    padding: 3px 4px;
    margin: 0 2px;
    position: relative;
    font-family: Arial, sans-serif;
    user-select: none;
    vertical-align: middle;
    box-sizing: border-box;
}
.poker-card-sm {
    width: 38px !important;
    height: 55px !important;
    padding: 2px 3px !important;
    border-radius: 5px !important;
}
.poker-card-sm .c-corner-top { font-size: 10px !important; }
.poker-card-sm .c-center-suit { font-size: 16px !important; margin-top: 4px !important; }
.poker-card-sm .c-corner-bot { font-size: 10px !important; bottom: 2px !important; right: 3px !important; }

.card-red { color: #dc2626 !important; }
.card-black { color: #0f172a !important; }

.c-corner-top {
    font-size: 11px;
    font-weight: 900;
    line-height: 1.0;
    text-align: left;
}
.c-center-suit {
    font-size: 22px;
    text-align: center;
    line-height: 1.0;
    margin-top: 7px;
}
.c-corner-bot {
    font-size: 11px;
    font-weight: 900;
    line-height: 1.0;
    text-align: right;
    position: absolute;
    bottom: 3px;
    right: 4px;
}

/* Face Down Casino Card Back */
.card-back-casino {
    background: repeating-linear-gradient(
        45deg,
        #1e40af,
        #1e40af 4px,
        #172554 4px,
        #172554 8px
    ) !important;
    border: 2px solid #e2e8f0 !important;
    box-shadow: 0 3px 8px rgba(0, 0, 0, 0.6) !important;
}

/* Empty Community Card Slot */
.card-slot-empty {
    display: inline-block;
    width: 52px;
    height: 76px;
    background: rgba(0, 0, 0, 0.25);
    border-radius: 6px;
    border: 1.5px dashed rgba(255, 215, 0, 0.35);
    margin: 0 2px;
    vertical-align: middle;
    box-sizing: border-box;
}

/* Player Seat Pods */
.player-pod {
    background: rgba(11, 20, 30, 0.93);
    border: 2px solid #293d52;
    border-radius: 12px;
    padding: 7px 9px;
    text-align: center;
    box-shadow: 0 6px 14px rgba(0, 0, 0, 0.5);
    margin: 2px;
    min-width: 128px;
    box-sizing: border-box;
    position: relative;
}
.pod-hero {
    border: 2.5px solid #22c55e !important;
    background: rgba(12, 36, 25, 0.96) !important;
    box-shadow: 0 0 18px rgba(34, 197, 94, 0.4) !important;
    min-width: 205px;
    padding: 8px 14px;
}
.pod-active {
    border: 2.5px solid #facc15 !important;
    box-shadow: 0 0 20px rgba(250, 204, 21, 0.75) !important;
    animation: activePulse 1.5s infinite ease-in-out;
}
@keyframes activePulse {
    0% { box-shadow: 0 0 12px rgba(250, 204, 21, 0.55); }
    50% { box-shadow: 0 0 24px rgba(250, 204, 21, 0.95); }
    100% { box-shadow: 0 0 12px rgba(250, 204, 21, 0.55); }
}
.pod-folded {
    opacity: 0.42;
    filter: grayscale(75%);
    border-color: #475569 !important;
}

/* Active Player Clocking Widget Inside Pod */
.pod-clock-wrap {
    margin-top: 5px;
    background: rgba(0, 0, 0, 0.45);
    border-radius: 6px;
    padding: 3px 6px;
    border: 1px solid rgba(255, 255, 255, 0.12);
}
.pod-clock-text {
    font-size: 11px;
    font-weight: 900;
    letter-spacing: 0.3px;
    display: flex;
    justify-content: space-between;
    align-items: center;
}
.pod-clock-bar-bg {
    width: 100%;
    height: 4px;
    background: #1e293b;
    border-radius: 3px;
    overflow: hidden;
    margin-top: 3px;
}
.pod-clock-bar-fill {
    height: 100%;
    border-radius: 3px;
    transition: width 0.4s linear;
}

/* Seat Badges */
.dealer-puck {
    background: #ffd700;
    color: #0f172a;
    font-weight: 900;
    font-size: 10px;
    border-radius: 50%;
    width: 18px;
    height: 18px;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    box-shadow: 0 2px 5px rgba(0, 0, 0, 0.6);
    border: 1px solid #ffffff;
    margin-right: 4px;
}
.badge-rf { background: #0284c7; color: #fff; padding: 1px 5px; border-radius: 4px; font-size: 9px; font-weight: 700; }
.badge-dqn { background: #c2410c; color: #fff; padding: 1px 5px; border-radius: 4px; font-size: 9px; font-weight: 700; }
.badge-human { background: #15803d; color: #fff; padding: 1px 5px; border-radius: 4px; font-size: 9px; font-weight: 700; }
.seat-last-act {
    display: inline-block;
    margin-top: 3px;
    font-size: 10px;
    font-weight: 700;
    padding: 1px 7px;
    border-radius: 8px;
    background: rgba(30, 41, 59, 0.9);
    color: #cbd5e1;
    border: 1px solid #334155;
}

/* Right Side Panel Styling */
.side-panel-card {
    background: rgba(11, 19, 30, 0.92);
    border: 1px solid #26384d;
    border-radius: 12px;
    padding: 10px 12px;
    margin-bottom: 10px;
    box-shadow: 0 4px 14px rgba(0, 0, 0, 0.4);
}
.side-panel-title {
    font-size: 13px;
    font-weight: 800;
    color: #fbbf24;
    text-transform: uppercase;
    letter-spacing: 0.7px;
    margin-bottom: 8px;
    border-bottom: 1px solid #1e293b;
    padding-bottom: 4px;
}

/* Portrait Device Notice (Shown only on narrow portrait phones) */
.landscape-tip {
    display: none;
}
@media screen and (orientation: portrait) and (max-width: 700px) {
    .landscape-tip {
        display: block;
        background: rgba(234, 179, 8, 0.16);
        border: 1px solid #eab308;
        color: #fef08a;
        border-radius: 8px;
        padding: 5px 10px;
        font-size: 11px;
        text-align: center;
        margin-bottom: 6px;
    }
}

/* Landscape Table Inner Slots */
.felt-side-slot {
    width: 21%;
    min-width: 120px;
}
.felt-center-slot {
    width: 58%;
}

/* Compact Landscape Scaling for Smaller Screens (Phones/Tablets in Landscape) */
@media screen and (max-width: 1050px) {
    .block-container {
        padding: 0.25rem 0.45rem !important;
    }
    .felt-table {
        border-width: 8px !important;
        border-radius: 85px !important;
        padding: 10px 8px !important;
    }
    .felt-table::before {
        top: 6px; left: 6px; right: 6px; bottom: 6px;
        border-radius: 75px !important;
    }
    .felt-side-slot {
        width: 22% !important;
        min-width: 82px !important;
    }
    .felt-center-slot {
        width: 56% !important;
    }
    .poker-card {
        width: 38px !important;
        height: 55px !important;
    }
    .poker-card-sm {
        width: 28px !important;
        height: 41px !important;
    }
    .poker-card-sm .c-center-suit { font-size: 12px !important; margin-top: 2px !important; }
    .poker-card-sm .c-corner-top, .poker-card-sm .c-corner-bot { font-size: 8px !important; }
    .card-slot-empty {
        width: 38px !important;
        height: 55px !important;
    }
    .c-center-suit { font-size: 16px !important; margin-top: 4px !important; }
    .c-corner-top, .c-corner-bot { font-size: 9px !important; }
    .player-pod {
        min-width: 80px !important;
        padding: 4px 5px !important;
        font-size: 10.5px !important;
    }
    .pod-hero { min-width: 145px !important; }
    .center-action-banner {
        min-width: 160px !important;
        padding: 5px 10px !important;
    }
    .center-action-main { font-size: 12px !important; }
    .pot-chip-pill { font-size: 12.5px !important; padding: 3px 11px !important; }
}
</style>
"""
st.html(POKER_CSS)

# ==============================================================================
# CARD DECK & EXACT 7-CARD POKER EVALUATOR
# ==============================================================================
SUIT_SYMBOLS = {'s': '♠', 'h': '♥', 'd': '♦', 'c': '♣'}
RANK_NAMES = {
    2: '2', 3: '3', 4: '4', 5: '5', 6: '6', 7: '7', 8: '8',
    9: '9', 10: '10', 11: 'J', 12: 'Q', 13: 'K', 14: 'A'
}
REV_SUIT_MAP = {'c': 0, 'd': 1, 'h': 2, 's': 3}


class Card:
    def __init__(self, rank, suit):
        self.rank = rank
        self.suit = suit

    def __getitem__(self, idx):
        if idx == 0:
            return self.rank
        if idx == 1:
            return self.suit
        raise IndexError(f"Card index {idx} out of range")

    def __iter__(self):
        yield self.rank
        yield self.suit

    def __len__(self):
        return 2

    def __repr__(self):
        return f"Card({self.rank}, '{self.suit}')"


def card_rank(c):
    return c.rank if hasattr(c, 'rank') else c[0]


def card_suit(c):
    return c.suit if hasattr(c, 'suit') else c[1]


def card_to_tuple(c):
    return (card_rank(c), card_suit(c))


def card_to_html(c, hidden=False, small=False):
    sz_cls = " poker-card-sm" if small else ""
    if hidden:
        return f'<div class="poker-card{sz_cls} card-back-casino"></div>'
    r = card_rank(c)
    s = card_suit(c)
    r_str = RANK_NAMES.get(r, str(r))
    s_sym = SUIT_SYMBOLS.get(s, str(s))
    c_class = "card-red" if s in ['h', 'd'] else "card-black"
    return (
        f'<div class="poker-card{sz_cls} {c_class}">'
        f'<div class="c-corner-top">{r_str}{s_sym}</div>'
        f'<div class="c-center-suit">{s_sym}</div>'
        f'<div class="c-corner-bot">{r_str}{s_sym}</div>'
        f'</div>'
    )


class Deck:
    def __init__(self):
        self.cards = [Card(r, s) for r in range(2, 15) for s in ['s', 'h', 'd', 'c']]
        random.shuffle(self.cards)

    def deal(self, n=1):
        if n == 1:
            return self.cards.pop()
        return [self.cards.pop() for _ in range(n)]


def eval_5_cards(cards):
    """Exact 5-card Texas Hold'em evaluator with full kicker tie-breakers."""
    ranks = sorted([card_rank(c) for c in cards], reverse=True)
    suits = [card_suit(c) for c in cards]
    is_flush = len(set(suits)) == 1

    unique_ranks = sorted(list(set(ranks)), reverse=True)
    is_straight = False
    straight_high = 0
    if len(unique_ranks) == 5:
        if unique_ranks[0] - unique_ranks[4] == 4:
            is_straight = True
            straight_high = unique_ranks[0]
        elif unique_ranks == [14, 5, 4, 3, 2]:  # Wheel straight (A-2-3-4-5)
            is_straight = True
            straight_high = 5

    # Sort by frequency descending, then rank descending
    counts = sorted(Counter(ranks).items(), key=lambda x: (x[1], x[0]), reverse=True)

    if is_straight and is_flush:
        if straight_high == 14:
            return (8, [14], "Royal Flush")
        return (8, [straight_high], f"Straight Flush ({RANK_NAMES[straight_high]} High)")
    if counts[0][1] == 4:
        return (7, [counts[0][0], counts[1][0]], f"Four of a Kind ({RANK_NAMES[counts[0][0]]}s)")
    if counts[0][1] == 3 and counts[1][1] == 2:
        return (6, [counts[0][0], counts[1][0]], f"Full House ({RANK_NAMES[counts[0][0]]}s full)")
    if is_flush:
        return (5, ranks, f"Flush ({RANK_NAMES[ranks[0]]} High)")
    if is_straight:
        return (4, [straight_high], f"Straight ({RANK_NAMES[straight_high]} High)")
    if counts[0][1] == 3:
        kickers = [r for r, c in counts if c == 1]
        return (3, [counts[0][0]] + kickers, f"Three of a Kind ({RANK_NAMES[counts[0][0]]}s)")
    if counts[0][1] == 2 and counts[1][1] == 2:
        p1, p2 = counts[0][0], counts[1][0]
        kicker = [counts[2][0]]
        return (2, [p1, p2] + kicker, f"Two Pair ({RANK_NAMES[p1]}s & {RANK_NAMES[p2]}s)")
    if counts[0][1] == 2:
        kickers = [r for r, c in counts if c == 1]
        return (1, [counts[0][0]] + kickers, f"One Pair ({RANK_NAMES[counts[0][0]]}s)")
    return (0, ranks, f"High Card ({RANK_NAMES[ranks[0]]})")


def eval_7_cards(cards):
    card_tuples = [card_to_tuple(c) for c in cards]
    best = None
    for five in itertools.combinations(card_tuples, 5):
        score = eval_5_cards(five)
        if best is None or (score[0], score[1]) > (best[0], best[1]):
            best = score
    return best


# ==============================================================================
# AI MODELS LOADER (Random Forest & DQN Variants)
# ==============================================================================
FEATURE_COLS = [
    'c1_rank', 'c1_suit', 'c2_rank', 'c2_suit', 'is_pair', 'is_suited',
    'high_card', 'low_card', 'street_num', 'pot_before', 'to_call',
    'pot_odds', 'stack_before', 'players_active'
]
NORM_MEANS = np.array([8.0, 1.5, 8.0, 1.5, 0.08, 0.24, 9.8, 6.2, 0.8, 45.0, 8.0, 0.20, 950.0, 4.0])
NORM_STDS  = np.array([3.7, 1.1, 3.7, 1.1, 0.27, 0.43, 3.1, 3.1, 0.9, 80.0, 18.0, 0.18, 250.0, 1.2])


@st.cache_resource(show_spinner="Loading AI Poker Engines...")
def load_models():
    rf_model = None
    if os.path.exists('models/paper_random_forest.joblib'):
        rf_model = joblib.load('models/paper_random_forest.joblib')

    dqn_weights_1 = None
    if os.path.exists('models/paper_dqn_weights.joblib'):
        dqn_weights_1 = joblib.load('models/paper_dqn_weights.joblib')

    dqn_variants = {}
    if dqn_weights_1 is not None:
        dqn_variants['Agent 2'] = dqn_weights_1
        dqn_variants['Agent 3'] = {
            'W1': dqn_weights_1['W1'] * 1.08, 'b1': dqn_weights_1['b1'],
            'W2': dqn_weights_1['W2'] * 1.04, 'b2': dqn_weights_1['b2'],
            'W3': dqn_weights_1['W3'] * 1.12, 'b3': dqn_weights_1['b3']
        }
        dqn_variants['Agent 4'] = {
            'W1': dqn_weights_1['W1'] * 0.94, 'b1': dqn_weights_1['b1'],
            'W2': dqn_weights_1['W2'] * 0.96, 'b2': dqn_weights_1['b2'],
            'W3': dqn_weights_1['W3'] * 0.92, 'b3': dqn_weights_1['b3']
        }
        dqn_variants['Agent 5'] = {
            'W1': dqn_weights_1['W1'] * 1.15, 'b1': dqn_weights_1['b1'],
            'W2': dqn_weights_1['W2'] * 1.08, 'b2': dqn_weights_1['b2'],
            'W3': dqn_weights_1['W3'] * 1.20, 'b3': dqn_weights_1['b3']
        }
    return rf_model, dqn_variants


RF_MODEL, DQN_VARIANTS = load_models()


def get_ai_action(model_family, hole_cards, street_idx, pot, to_call, stack, active_count):
    try:
        c1, c2 = hole_cards[0], hole_cards[1]
        r1, s1 = card_rank(c1), card_suit(c1)
        r2, s2 = card_rank(c2), card_suit(c2)
        is_pair = 1 if r1 == r2 else 0
        is_suited = 1 if s1 == s2 else 0
        high_card = max(r1, r2)
        low_card = min(r1, r2)
        pot_odds = to_call / (pot + to_call + 1e-5)

        feats = [
            r1, REV_SUIT_MAP.get(s1, 0),
            r2, REV_SUIT_MAP.get(s2, 0),
            is_pair, is_suited, high_card, low_card,
            street_idx, pot, to_call, pot_odds, stack, active_count
        ]

        if 'Random Forest' in model_family and RF_MODEL is not None:
            df_feat = pd.DataFrame([feats], columns=FEATURE_COLS)
            action = int(RF_MODEL.predict(df_feat)[0])
            return action, "RF Consensus"

        if 'Deep Q-Network' in model_family and DQN_VARIANTS:
            agent_key = 'Agent 2'
            for k in ['Agent 3', 'Agent 4', 'Agent 5']:
                if k in model_family:
                    agent_key = k
                    break
            w = DQN_VARIANTS.get(agent_key, list(DQN_VARIANTS.values())[0])
            x = ((np.array(feats) - NORM_MEANS) / NORM_STDS).reshape(1, -1)
            z1 = np.maximum(0, np.dot(x, w['W1']) + w['b1'])
            z2 = np.maximum(0, np.dot(z1, w['W2']) + w['b2'])
            q = np.array(np.dot(z2, w['W3']) + w['b3']).flatten()
            action = int(np.argmax(q))
            return action, f"DQN ({agent_key})"
    except Exception:
        pass

    # Safe heuristic fallback
    c1, c2 = hole_cards[0], hole_cards[1]
    high_card = max(card_rank(c1), card_rank(c2))
    is_pair = (card_rank(c1) == card_rank(c2))
    if is_pair or high_card >= 12:
        return (2 if high_card >= 13 else 1), "Pot Strength"
    return (0 if to_call > 20 else 1), "Pot Odds"


# ==============================================================================
# THREAD-SAFE MULTIPLAYER POKER ENGINE (2 TO 8 PLAYERS, SIDE POTS, 60S CLOCK)
# ==============================================================================
class PokerRoom:
    def __init__(self, room_id, host_name, host_token, n_humans=2, n_rf=2, n_dqn=2, chips=1000, sb=10, bb=20):
        self.lock = threading.RLock()
        self.room_id = room_id
        self.host_name = host_name
        self.host_token = host_token
        self.target_humans = n_humans
        self.n_rf = n_rf
        self.n_dqn = n_dqn
        self.starting_chips = chips
        self.sb = sb
        self.bb = bb

        self.deck = Deck()
        self.community_cards = []
        self.pot = 0
        self.current_highest_bet = bb
        self.dealer_pos = -1  # First deal advances to Seat 0
        self.current_actor_idx = 0
        self.game_phase = 'WAITING_FOR_PLAYERS'
        self.hand_num = 0
        self.action_log = []
        self.acted_in_round = set()
        self.raises_this_street = 0
        self.turn_start_time = time.time()
        self.bot_think_delay = 0.0
        self.version = 0

        self.center_action = {
            "text": f"Table {room_id} Created — Waiting for players",
            "sub": "Share the room code so friends can take a seat.",
            "tone": "info"
        }
        self.players = []
        self._init_roster(host_name, host_token)

    def _init_roster(self, host_name, host_token):
        self.players = []
        p_id = 0
        # Host (Seat 1)
        self.players.append({
            'id': p_id, 'name': host_name, 'token': host_token,
            'pin': str(random.randint(1000, 9999)),
            'is_human': True, 'family': 'Human Player',
            'chips': self.starting_chips, 'total_buyin': self.starting_chips,
            'hole': [], 'folded': False, 'current_bet': 0,
            'total_bet': 0, 'wins': 0, 'last_action': ''
        })
        p_id += 1

        # Friend human seats
        for _ in range(1, self.target_humans):
            self.players.append({
                'id': p_id, 'name': f"Player {p_id + 1} (Open)", 'token': None,
                'pin': str(random.randint(1000, 9999)),
                'is_human': True, 'family': 'Human Player',
                'chips': self.starting_chips, 'total_buyin': self.starting_chips,
                'hole': [], 'folded': False, 'current_bet': 0,
                'total_bet': 0, 'wins': 0, 'last_action': ''
            })
            p_id += 1

        # Random Forest bots
        rf_seeds = [42, 9999, 1234, 777]
        for i in range(self.n_rf):
            s = rf_seeds[i % len(rf_seeds)]
            self.players.append({
                'id': p_id, 'name': f"RF Bot {i + 1}", 'token': None, 'pin': '',
                'is_human': False, 'family': f"Random Forest (S{s})",
                'chips': self.starting_chips, 'total_buyin': self.starting_chips,
                'hole': [], 'folded': False, 'current_bet': 0,
                'total_bet': 0, 'wins': 0, 'last_action': ''
            })
            p_id += 1

        # DQN bots
        dqn_agents = ['Agent 2', 'Agent 3', 'Agent 4', 'Agent 5']
        for i in range(self.n_dqn):
            a = dqn_agents[i % len(dqn_agents)]
            self.players.append({
                'id': p_id, 'name': f"DQN Bot {i + 1}", 'token': None, 'pin': '',
                'is_human': False, 'family': f"Deep Q-Network ({a})",
                'chips': self.starting_chips, 'total_buyin': self.starting_chips,
                'hole': [], 'folded': False, 'current_bet': 0,
                'total_bet': 0, 'wins': 0, 'last_action': ''
            })
            p_id += 1

    def _set_center_action(self, text, tone="info"):
        prev = self.center_action.get("text", "")
        sub = f"Previous: {prev}" if prev and prev != text else ""
        self.center_action = {"text": text, "sub": sub, "tone": tone}

    def join_human(self, player_name, player_token):
        with self.lock:
            for p in self.players:
                if p['token'] == player_token:
                    return p['id'], "Reconnected to your seat"
            for p in self.players:
                if p['is_human'] and p['token'] is None:
                    p['name'] = player_name
                    p['token'] = player_token
                    self.version += 1
                    msg = f"👋 {player_name} joined Seat #{p['id'] + 1}!"
                    self.action_log.append(msg)
                    self._set_center_action(msg, "info")
                    if self.is_ready_to_start() and self.game_phase == 'WAITING_FOR_PLAYERS':
                        self.deal_new_hand()
                    return p['id'], "Joined table successfully"
            return None, "No open human seats remaining"

    def reclaim_human_seat(self, player_name, pin_code, new_token):
        """Lets a disconnected friend reclaim their seat after a browser refresh."""
        with self.lock:
            clean_name = player_name.strip().lower()
            for p in self.players:
                if p['is_human'] and p['name'].strip().lower() == clean_name:
                    if str(p['pin']) == str(pin_code).strip():
                        p['token'] = new_token
                        self.version += 1
                        return p['id'], f"Welcome back, {p['name']}!"
                    return None, "Incorrect 4-digit Seat PIN for that player name."
            return None, "No seated human player found with that exact name."

    def fill_open_seats_with_ai(self):
        with self.lock:
            if self.game_phase != 'WAITING_FOR_PLAYERS':
                return
            for p in self.players:
                if p['is_human'] and p['token'] is None:
                    p['name'] = f"RF Sub {p['id'] + 1}"
                    p['family'] = "Random Forest (S42)"
                    p['is_human'] = False
            self.deal_new_hand()

    def is_ready_to_start(self):
        return not any(p['is_human'] and p['token'] is None for p in self.players)

    def get_current_actor(self):
        if 0 <= self.current_actor_idx < len(self.players):
            return self.players[self.current_actor_idx]
        return None

    def _find_next_able_idx(self, start_from_idx):
        """Bounded search for next non-folded player with chips > 0."""
        n = len(self.players)
        for offset in range(1, n + 1):
            idx = (start_from_idx + offset) % n
            p = self.players[idx]
            if not p['folded'] and p['chips'] > 0:
                return idx
        return None

    def _assign_turn(self, idx):
        self.current_actor_idx = idx
        self.turn_start_time = time.time()
        actor = self.players[idx]
        if not actor['is_human']:
            self.bot_think_delay = random.uniform(BOT_MIN_DELAY_SEC, BOT_MAX_DELAY_SEC)
        else:
            self.bot_think_delay = 0.0
        self.version += 1

    def deal_new_hand(self):
        with self.lock:
            self.hand_num += 1
            self.deck = Deck()
            self.community_cards = []
            self.pot = 0
            self.raises_this_street = 0
            self.version += 1

            for p in self.players:
                if p['chips'] <= 0:
                    p['chips'] = self.starting_chips
                    p['total_buyin'] += self.starting_chips
                p['hole'] = self.deck.deal(2)
                p['folded'] = False
                p['current_bet'] = 0
                p['total_bet'] = 0
                p['last_action'] = ''

            n = len(self.players)
            self.dealer_pos = (self.dealer_pos + 1) % n
            d = self.dealer_pos

            if n == 2:
                sb_idx = d
                bb_idx = (d + 1) % 2
            else:
                sb_idx = (d + 1) % n
                bb_idx = (d + 2) % n

            sb_p = self.players[sb_idx]
            bb_p = self.players[bb_idx]

            sb_amt = min(self.sb, sb_p['chips'])
            bb_amt = min(self.bb, bb_p['chips'])

            sb_p['chips'] -= sb_amt
            sb_p['current_bet'] = sb_amt
            sb_p['total_bet'] += sb_amt
            sb_p['last_action'] = f"SB ${sb_amt}"

            bb_p['chips'] -= bb_amt
            bb_p['current_bet'] = bb_amt
            bb_p['total_bet'] += bb_amt
            bb_p['last_action'] = f"BB ${bb_amt}"

            self.pot = sb_amt + bb_amt
            self.current_highest_bet = max(sb_amt, bb_amt)
            self.game_phase = 'PREFLOP'
            self.acted_in_round = set()

            self.action_log = [
                f"🃏 Hand #{self.hand_num} started (Blinds ${self.sb}/${self.bb})",
                f"• {sb_p['name']} posts Small Blind (${sb_amt})",
                f"• {bb_p['name']} posts Big Blind (${bb_amt})"
            ]
            self._set_center_action(
                f"🃏 Hand #{self.hand_num} Dealt — Blinds ${self.sb}/${self.bb}",
                "info"
            )

            # First to act preflop: UTG (left of BB), or SB in heads-up
            start_search = sb_idx - 1 if n == 2 else bb_idx
            first_act = self._find_next_able_idx(start_search)
            if first_act is None:
                self._runout_to_showdown()
            else:
                self._assign_turn(first_act)

    def _post_action_advance(self):
        active = [p for p in self.players if not p['folded']]
        if len(active) <= 1:
            winner = active[0]
            won = self.pot
            winner['chips'] += won
            self.pot = 0
            winner['wins'] += 1
            winner['last_action'] = f"Won ${won:,}"
            win_msg = f"🏆 {winner['name']} wins ${won:,} (all others folded)!"
            self.action_log.append(win_msg)
            self._set_center_action(win_msg, "win")
            self.game_phase = 'SHOWDOWN'
            self.version += 1
            return

        # Check if everyone who can still bet has acted and matched current_highest_bet
        all_settled = True
        able_to_bet = [p for p in active if p['chips'] > 0]
        for p in able_to_bet:
            if p['id'] not in self.acted_in_round or p['current_bet'] < self.current_highest_bet:
                all_settled = False
                break

        if all_settled:
            # If 0 or 1 active players have chips left, no more betting is possible -> run out board
            if len(able_to_bet) <= 1:
                self._runout_to_showdown()
            else:
                self._advance_street()
            return

        next_idx = self._find_next_able_idx(self.current_actor_idx)
        if next_idx is None:
            self._runout_to_showdown()
        else:
            self._assign_turn(next_idx)

    def _runout_to_showdown(self):
        """Deals remaining community cards cleanly when players are all-in."""
        for p in self.players:
            p['current_bet'] = 0
        self.current_highest_bet = 0
        while len(self.community_cards) < 5:
            needed = 3 if len(self.community_cards) == 0 else 1
            self.community_cards.extend(self.deck.deal(needed) if needed > 1 else [self.deck.deal()])
        self.action_log.append("⚡ All-in runout: Remaining community cards dealt!")
        self.game_phase = 'SHOWDOWN'
        self._resolve_showdown()

    def _advance_street(self):
        for p in self.players:
            p['current_bet'] = 0
            if not p['folded']:
                p['last_action'] = 'All-In' if p['chips'] == 0 else ''
        self.current_highest_bet = 0
        self.acted_in_round = set()
        self.raises_this_street = 0
        self.version += 1

        if self.game_phase == 'PREFLOP':
            self.community_cards.extend(self.deck.deal(3))
            self.game_phase = 'FLOP'
            msg = "✨ The Flop is Dealt!"
        elif self.game_phase == 'FLOP':
            self.community_cards.append(self.deck.deal())
            self.game_phase = 'TURN'
            msg = "✨ The Turn is Dealt!"
        elif self.game_phase == 'TURN':
            self.community_cards.append(self.deck.deal())
            self.game_phase = 'RIVER'
            msg = "✨ The River is Dealt!"
        elif self.game_phase == 'RIVER':
            self.game_phase = 'SHOWDOWN'
            self._resolve_showdown()
            return
        else:
            return

        self.action_log.append(msg)
        self._set_center_action(msg, "info")

        next_idx = self._find_next_able_idx(self.dealer_pos)
        if next_idx is None:
            self._runout_to_showdown()
        else:
            self._assign_turn(next_idx)

    def _resolve_showdown(self):
        active = [p for p in self.players if not p['folded']]
        n = len(self.players)

        # Evaluate each non-folded player's best 5-card hand
        eval_map = {}
        for p in active:
            score = eval_7_cards(p['hole'] + self.community_cards)
            eval_map[p['id']] = score
            c1, c2 = p['hole'][0], p['hole'][1]
            self.action_log.append(
                f"🃏 {p['name']} shows {RANK_NAMES[card_rank(c1)]}{SUIT_SYMBOLS[card_suit(c1)]} "
                f"{RANK_NAMES[card_rank(c2)]}{SUIT_SYMBOLS[card_suit(c2)]} → {score[-1]}"
            )

        # Exact multi-way side-pot distribution using each player's total_bet
        active_levels = sorted(set(p['total_bet'] for p in active if p['total_bet'] > 0))
        prev_level = 0
        total_payouts = Counter()
        winning_hand_names = {}

        # Clockwise seat ordering left of dealer for odd chip remainders
        cw_order = [(self.dealer_pos + k) % n for k in range(1, n + 1)]
        cw_rank = {pid: idx for idx, pid in enumerate(cw_order)}

        for level in active_levels:
            pot_slice = 0
            for p in self.players:
                contrib = min(p['total_bet'], level) - min(p['total_bet'], prev_level)
                if contrib > 0:
                    pot_slice += contrib

            eligible = [p for p in active if p['total_bet'] >= level]
            if eligible and pot_slice > 0:
                best_rank = max((eval_map[p['id']][0], eval_map[p['id']][1]) for p in eligible)
                slice_winners = [p for p in eligible if (eval_map[p['id']][0], eval_map[p['id']][1]) == best_rank]
                slice_winners.sort(key=lambda p: cw_rank[p['id']])

                split = pot_slice // len(slice_winners)
                rem = pot_slice % len(slice_winners)
                for idx, w in enumerate(slice_winners):
                    amt = split + (1 if idx < rem else 0)
                    total_payouts[w['id']] += amt
                    winning_hand_names[w['id']] = eval_map[w['id']][-1]
            prev_level = level

        # Refund any uncalled excess (e.g., if one player bet more than anyone matched)
        distributed = sum(total_payouts.values())
        uncalled = self.pot - distributed
        if uncalled > 0:
            top_bettor = max(self.players, key=lambda p: p['total_bet'])
            total_payouts[top_bettor['id']] += uncalled

        self.pot = 0
        summary_winners = []
        for p in self.players:
            won_amt = total_payouts.get(p['id'], 0)
            if won_amt > 0:
                p['chips'] += won_amt
                if p['id'] in winning_hand_names:
                    p['wins'] += 1
                    p['last_action'] = f"Won ${won_amt:,}"
                    summary_winners.append(f"{p['name']} (+${won_amt:,}, {winning_hand_names[p['id']]})")
                else:
                    p['last_action'] = f"Refund +${won_amt:,}"

        if summary_winners:
            headline = f"🏆 {' & '.join(summary_winners)}!"
        else:
            headline = "🏆 Showdown Complete!"
        self.action_log.append(headline)
        self._set_center_action(headline, "win")
        self.version += 1

    def handle_player_action(self, player_id, action_type, raise_amt=0, is_timeout=False):
        with self.lock:
            if self.game_phase in ['WAITING_FOR_PLAYERS', 'SHOWDOWN']:
                return False, "Hand not active"
            if self.current_actor_idx != player_id:
                return False, "Not your turn"

            p = self.players[player_id]
            to_call = max(0, self.current_highest_bet - p['current_bet'])
            to_call = min(to_call, p['chips'])
            prefix = "⏱️ " if is_timeout else ""
            suffix = " (60s expired)" if is_timeout else ""

            if action_type == 'fold':
                p['folded'] = True
                p['last_action'] = "Time Fold" if is_timeout else "Folded"
                msg = f"{prefix}🔴 {p['name']} folds{suffix}"
                self.action_log.append(msg)
                self._set_center_action(msg, "fold")
                self.acted_in_round.add(p['id'])

            elif action_type == 'check_call':
                p['chips'] -= to_call
                p['current_bet'] += to_call
                p['total_bet'] += to_call
                self.pot += to_call
                if to_call == 0:
                    p['last_action'] = "Time Check" if is_timeout else "Checks"
                    msg = f"{prefix}🟢 {p['name']} checks{suffix}"
                elif p['chips'] == 0:
                    p['last_action'] = f"All-In ${to_call}"
                    msg = f"🟢 {p['name']} calls ${to_call} (All-In!)"
                else:
                    p['last_action'] = f"Calls ${to_call}"
                    msg = f"🟢 {p['name']} calls ${to_call}"
                self.action_log.append(msg)
                self._set_center_action(msg, "call")
                self.acted_in_round.add(p['id'])

            elif action_type == 'raise':
                min_r = self.current_highest_bet + self.bb
                max_total = p['chips'] + p['current_bet']
                actual_r = min(max(min_r, raise_amt), max_total)
                added = max(0, actual_r - p['current_bet'])
                p['chips'] -= added
                p['current_bet'] += added
                p['total_bet'] += added
                self.pot += added
                if p['current_bet'] > self.current_highest_bet:
                    self.current_highest_bet = p['current_bet']
                    self.acted_in_round = {p['id']}
                    self.raises_this_street += 1
                else:
                    self.acted_in_round.add(p['id'])

                if p['chips'] == 0:
                    p['last_action'] = f"All-In ${p['current_bet']}"
                    msg = f"🟡 {p['name']} goes All-In (${p['current_bet']})!"
                else:
                    p['last_action'] = f"Raises ${p['current_bet']}"
                    msg = f"🟡 {p['name']} raises to ${p['current_bet']}"
                self.action_log.append(msg)
                self._set_center_action(msg, "raise")

            elif action_type == 'all_in':
                added = p['chips']
                p['chips'] = 0
                p['current_bet'] += added
                p['total_bet'] += added
                self.pot += added
                if p['current_bet'] > self.current_highest_bet:
                    self.current_highest_bet = p['current_bet']
                    self.acted_in_round = {p['id']}
                    self.raises_this_street += 1
                else:
                    self.acted_in_round.add(p['id'])
                p['last_action'] = f"All-In ${p['current_bet']}"
                msg = f"🟡 {p['name']} goes All-In (${p['current_bet']})!"
                self.action_log.append(msg)
                self._set_center_action(msg, "raise")

            self.version += 1
            self._post_action_advance()
            return True, "Action processed"

    def step_bot_if_ready(self):
        """Executes ONE bot's decision once its 3-4s delay elapses. Returns True if state changed."""
        with self.lock:
            if self.game_phase not in ['PREFLOP', 'FLOP', 'TURN', 'RIVER']:
                return False
            actor = self.get_current_actor()
            if actor is None or actor['is_human'] or actor['folded'] or actor['chips'] <= 0:
                return False

            elapsed = time.time() - self.turn_start_time
            if elapsed < self.bot_think_delay:
                return False

            to_call = max(0, self.current_highest_bet - actor['current_bet'])
            to_call = min(to_call, actor['chips'])
            active_count = len([x for x in self.players if not x['folded']])
            street_map = {'PREFLOP': 0, 'FLOP': 1, 'TURN': 2, 'RIVER': 3}
            street_idx = street_map.get(self.game_phase, 0)

            act, reason = get_ai_action(
                actor['family'], actor['hole'], street_idx,
                self.pot, to_call, actor['chips'], active_count
            )

            # Cap endless bot re-raise wars per street (max 3 raises/street)
            if act == 2 and self.raises_this_street >= 3:
                act = 1

            if act == 0 and to_call > 0:
                actor['folded'] = True
                actor['last_action'] = "Folded"
                msg = f"🔴 {actor['name']} folds"
                self.action_log.append(f"{msg} [{reason}]")
                self._set_center_action(msg, "fold")
                self.acted_in_round.add(actor['id'])
            elif act == 2 and actor['chips'] > to_call:
                raise_target = min(self.current_highest_bet + self.bb, actor['chips'] + actor['current_bet'])
                added = raise_target - actor['current_bet']
                actor['chips'] -= added
                actor['current_bet'] = raise_target
                actor['total_bet'] += added
                self.pot += added
                self.current_highest_bet = raise_target
                self.acted_in_round = {actor['id']}
                self.raises_this_street += 1
                actor['last_action'] = f"Raises ${raise_target}"
                msg = f"🟡 {actor['name']} raises to ${raise_target}"
                self.action_log.append(f"{msg} [{reason}]")
                self._set_center_action(msg, "raise")
            else:
                actor['chips'] -= to_call
                actor['current_bet'] += to_call
                actor['total_bet'] += to_call
                self.pot += to_call
                if to_call == 0:
                    actor['last_action'] = "Checks"
                    msg = f"🟢 {actor['name']} checks"
                else:
                    actor['last_action'] = f"Calls ${to_call}"
                    msg = f"🟢 {actor['name']} calls ${to_call}"
                self.action_log.append(f"{msg} [{reason}]")
                self._set_center_action(msg, "call")
                self.acted_in_round.add(actor['id'])

            self.version += 1
            self._post_action_advance()
            return True

    def enforce_turn_timeout(self):
        """Enforces the 60s (1-minute) turn clock for the active player. Returns True if timed out."""
        with self.lock:
            if self.game_phase not in ['PREFLOP', 'FLOP', 'TURN', 'RIVER']:
                return False
            elapsed = time.time() - self.turn_start_time
            if elapsed < TURN_TIMEOUT_SECONDS:
                return False

            actor = self.get_current_actor()
            if not actor or actor['folded']:
                return False

            to_call = max(0, self.current_highest_bet - actor['current_bet'])
            if to_call == 0:
                self.handle_player_action(actor['id'], 'check_call', is_timeout=True)
            else:
                self.handle_player_action(actor['id'], 'fold', is_timeout=True)
            return True


# ==============================================================================
# GLOBAL SERVER STATE (Shared Across All Connected Friends)
# ==============================================================================
@st.cache_resource
def get_server_rooms():
    return {}


@st.cache_resource
def get_server_lock():
    return threading.RLock()


SERVER_ROOMS = get_server_rooms()
SERVER_LOCK = get_server_lock()

if 'session_token' not in st.session_state:
    st.session_state.session_token = str(uuid.uuid4())[:10]

if 'active_room_id' not in st.session_state:
    st.session_state.active_room_id = None

if 'default_room_code' not in st.session_state:
    st.session_state.default_room_code = f"PKR-{random.randint(100, 999)}"

# Read invite room code from URL (?room=POKER-888)
url_room_code = st.query_params.get("room", "").strip().upper()


# ==============================================================================
# HELPER: CLOCKWISE LANDSCAPE SEATING LAYOUT
# ==============================================================================
def split_clockwise_seats(players, hero_player):
    """Places Hero at bottom-center and distributes opponents clockwise around the landscape oval."""
    n = len(players)
    if hero_player is not None:
        h_idx = next((i for i, p in enumerate(players) if p['id'] == hero_player['id']), 0)
        cw_opps = [players[(h_idx + k) % n] for k in range(1, n)]
    else:
        cw_opps = list(players)

    m = len(cw_opps)
    if m == 0:
        return [], None, None
    if m == 1:
        return [cw_opps[0]], None, None
    if m == 2:
        return [cw_opps[0], cw_opps[1]], None, None
    if m == 3:
        return [cw_opps[1]], cw_opps[0], cw_opps[2]
    # 4 to 7 opponents (5 to 8 total players):
    # cw_opps[0] sits on Left (acts next after Hero), cw_opps[-1] sits on Right (acts just before Hero)
    left_p = cw_opps[0]
    right_p = cw_opps[-1]
    top_ps = cw_opps[1:-1]
    return top_ps, left_p, right_p


# ==============================================================================
# VIEW 1: LOBBY & MULTIPLAYER ROOM SETUP
# ==============================================================================
if st.session_state.active_room_id is None:
    st.html("""
    <div style="text-align: center; padding: 14px 8px 6px 8px;">
        <h1 style="font-size: clamp(24px, 4vw, 40px); font-weight: 900; color: #ffd700; letter-spacing: 1px; text-shadow: 0 4px 20px rgba(255,215,0,0.4); margin-bottom: 4px;">
            ♠️ TEXAS HOLD'EM MULTIPLAYER AI CHAMPIONSHIP
        </h1>
        <p style="font-size: clamp(13px, 1.8vw, 16px); color: #cbd5e1; max-width: 820px; margin: 0 auto 10px auto;">
            Full Landscape Pro Table — Compete online with friends against trained <b>Random Forest</b> & <b>Deep Q-Network (DQN)</b> bots.
        </p>
    </div>
    """)

    # If arriving via an invite link (?room=...), prioritize Join tab
    if url_room_code:
        tab_join, tab_host = st.tabs(["🎟️ Join Invited Room", "👑 Host a New Table"])
    else:
        tab_host, tab_join = st.tabs(["👑 Host a New Table", "🎟️ Join Existing Room"])

    with tab_host:
        c1, c2 = st.columns([1.25, 1])
        with c1:
            st.markdown("### 🛠️ Table & Roster Configuration")
            col_n, col_r = st.columns(2)
            with col_n:
                host_name = st.text_input("Your Name:", value="Host Player", key="h_name")
            with col_r:
                default_code = st.session_state.default_room_code
                room_code_input = st.text_input("Room Code:", value=default_code, key="h_code")

            st.markdown("##### 👥 Seat Lineup (Supports 2–8 Players, Ideal for 5–6 Players)")
            col_h, col_rf, col_dqn = st.columns(3)
            with col_h:
                n_humans = st.slider("👤 Human Players", min_value=1, max_value=6, value=2, step=1)
            with col_rf:
                n_rf = st.slider("🌲 Random Forest Bots", min_value=0, max_value=4, value=2, step=1)
            with col_dqn:
                n_dqn = st.slider("⚡ DQN Bots", min_value=0, max_value=4, value=2, step=1)

            total_players = n_humans + n_rf + n_dqn
            if total_players < 2:
                st.error("Table requires at least 2 total players.")
            elif total_players > 8:
                st.error("Maximum 8 players per table supported.")
            else:
                st.info(f"📋 **{total_players}-Player Table Ready:** {n_humans} Human + {n_rf} Random Forest + {n_dqn} DQN")

            starting_chips = st.select_slider(
                "Starting Stack:",
                options=[1000, 2500, 5000],
                value=1000,
                format_func=lambda x: f"${x:,} Chips"
            )

            if st.button("🚀 CREATE ROOM & ENTER TABLE", type="primary", disabled=(total_players < 2 or total_players > 8), use_container_width=True):
                clean_code = (room_code_input.strip().upper() or default_code)
                with SERVER_LOCK:
                    if clean_code in SERVER_ROOMS and len([p for p in SERVER_ROOMS[clean_code].players if p['is_human'] and p['token']]) > 1:
                        st.warning(f"Room '{clean_code}' already has active players! Choose another code or join it.")
                    else:
                        new_room = PokerRoom(
                            room_id=clean_code,
                            host_name=host_name.strip() or "Host",
                            host_token=st.session_state.session_token,
                            n_humans=n_humans,
                            n_rf=n_rf,
                            n_dqn=n_dqn,
                            chips=starting_chips
                        )
                        SERVER_ROOMS[clean_code] = new_room
                        st.session_state.active_room_id = clean_code
                        st.query_params["room"] = clean_code
                        if n_humans == 1:
                            new_room.deal_new_hand()
                        st.rerun()

        with c2:
            st.html("""
            <div style="background: rgba(15, 25, 38, 0.95); border: 1.5px solid #2b4460; border-radius: 14px; padding: 18px 20px; box-shadow: 0 10px 28px rgba(0,0,0,0.55); margin-top: 8px;">
                <h4 style="color: #38bdf8; margin-top: 0;">🌐 Pro Casino Table Features</h4>
                <div style="font-size: 13.5px; color: #e2e8f0; line-height: 1.75;">
                    • <b>Full Landscape View:</b> Clockwise casino oval seating engineered for 5–6+ player widescreen play.<br>
                    • <b>⏱️ 60s Live Player Clock:</b> Active seat displays a ticking 1-minute countdown & bar directly on the player.<br>
                    • <b>🤖 3–4s Realistic AI Pace:</b> RF & DQN bots deliberate for 3–4 seconds before acting one-by-one.<br>
                    • <b>📢 Center Table Announcements:</b> Every fold, check, call, raise, and win flashes clearly at table center.<br>
                    • <b>⚖️ True Side Pots:</b> Exact multi-way all-in side-pot math and kicker evaluation.<br>
                    • <b>🔗 Online Friend Play:</b> Share your Room Code or <code>?room=CODE</code> invite link across devices.
                </div>
            </div>
            """)

    with tab_join:
        j_col1, j_col2 = st.columns([1, 1.25])
        with j_col1:
            st.markdown("### 🚪 Join a Friend's Table")
            join_code = st.text_input("Room Code:", value=url_room_code, placeholder="e.g. PKR-888", key="j_code")
            join_name = st.text_input("Your Player Name:", value="Player 2", key="j_name")

            btn_j1, btn_j2 = st.columns(2)
            with btn_j1:
                if st.button("👉 JOIN SEAT", type="primary", use_container_width=True):
                    target_code = join_code.strip().upper()
                    with SERVER_LOCK:
                        room = SERVER_ROOMS.get(target_code)
                    if not room:
                        st.error(f"❌ Room '{target_code}' not found on this server.")
                    else:
                        seat_id, msg = room.join_human(join_name.strip() or "Guest", st.session_state.session_token)
                        if seat_id is not None:
                            st.session_state.active_room_id = target_code
                            st.query_params["room"] = target_code
                            st.success(f"✅ {msg} (Seat #{seat_id + 1})")
                            st.rerun()
                        else:
                            st.error(f"❌ {msg}")
            with btn_j2:
                if st.button("👀 SPECTATE", use_container_width=True):
                    target_code = join_code.strip().upper()
                    with SERVER_LOCK:
                        room = SERVER_ROOMS.get(target_code)
                    if not room:
                        st.error(f"❌ Room '{target_code}' not found.")
                    else:
                        st.session_state.active_room_id = target_code
                        st.query_params["room"] = target_code
                        st.rerun()

            with st.expander("🔄 Refreshed Browser? Reclaim Your Seat"):
                reclaim_pin = st.text_input("4-Digit Seat PIN (shown in your table top bar):", max_chars=4, key="reclaim_pin")
                if st.button("Rejoin Existing Seat", use_container_width=True):
                    target_code = join_code.strip().upper()
                    with SERVER_LOCK:
                        room = SERVER_ROOMS.get(target_code)
                    if not room:
                        st.error(f"Room '{target_code}' not found.")
                    else:
                        seat_id, msg = room.reclaim_human_seat(join_name, reclaim_pin, st.session_state.session_token)
                        if seat_id is not None:
                            st.session_state.active_room_id = target_code
                            st.query_params["room"] = target_code
                            st.rerun()
                        else:
                            st.error(msg)

        with j_col2:
            st.markdown("### 📡 Live Tables on This Server")
            with SERVER_LOCK:
                rooms_snapshot = list(SERVER_ROOMS.items())
            if rooms_snapshot:
                for r_id, r in rooms_snapshot:
                    seated = len([p for p in r.players if p['is_human'] and p['token'] is not None])
                    st.html(f"""
                    <div style="background: rgba(15, 23, 42, 0.85); border: 1px solid #334155; border-radius: 10px; padding: 10px 14px; margin-bottom: 8px;">
                        <b>🏠 {r_id}</b> &nbsp;|&nbsp; Host: {r.host_name} &nbsp;|&nbsp; 👤 Humans: {seated}/{r.target_humans} &nbsp;|&nbsp; 🤖 Bots: {r.n_rf + r.n_dqn}<br>
                        <span style="font-size:12px; color:#94a3b8;">Stage: {r.game_phase} &nbsp;|&nbsp; Pot: ${r.pot:,} &nbsp;|&nbsp; Total Seats: {len(r.players)}</span>
                    </div>
                    """)
            else:
                st.caption("No active rooms yet. Host a table to get started!")

# ==============================================================================
# VIEW 2: FULL LANDSCAPE LIVE CASINO TABLE
# ==============================================================================
else:
    @st.fragment(run_every="1s")
    def render_live_table(room_id):
        with SERVER_LOCK:
            room = SERVER_ROOMS.get(room_id)
        if not room:
            st.warning("Room closed or not found.")
            if st.button("Return to Lobby"):
                st.session_state.active_room_id = None
                st.query_params.clear()
                st.rerun()
            return

        # 1. Advance bot after its 3-4s thinking delay OR enforce 60s player clock (single-pass, zero rerun lag)
        if room.game_phase in ['PREFLOP', 'FLOP', 'TURN', 'RIVER']:
            if not room.step_bot_if_ready():
                room.enforce_turn_timeout()

        my_token = st.session_state.session_token
        my_player = next((p for p in room.players if p['token'] == my_token), None)

        # Compute remaining 60-second clock for active seat
        remaining = TURN_TIMEOUT_SECONDS
        timer_color = "#22c55e"
        if room.game_phase in ['PREFLOP', 'FLOP', 'TURN', 'RIVER']:
            elapsed = time.time() - room.turn_start_time
            remaining = max(0, int(round(TURN_TIMEOUT_SECONDS - elapsed)))
            timer_color = "#22c55e" if remaining > 25 else ("#facc15" if remaining > 12 else "#ef4444")

        # Portrait tip for mobile phones
        st.html('<div class="landscape-tip">📱 Rotate your phone horizontally to <b>Landscape Mode</b> for the full casino table view!</div>')

        # Top Compact Header Bar
        top_c1, top_c2 = st.columns([5.2, 0.9])
        with top_c1:
            pin_txt = f"&nbsp;|&nbsp; PIN: <code>{my_player['pin']}</code>" if my_player else "&nbsp;|&nbsp; <i>Spectator</i>"
            stage_cls = "stage-pill stage-pill-showdown" if room.game_phase == 'SHOWDOWN' else "stage-pill"
            st.html(f"""
            <div class="top-header-strip">
                <div>
                    <b style="color:#ffd700;">♠️ {room_id}</b> &nbsp;|&nbsp;
                    Hand <b>#{room.hand_num}</b> &nbsp;|&nbsp;
                    Blinds <b>${room.sb}/${room.bb}</b> &nbsp;|&nbsp;
                    Players: <b>{len(room.players)}</b>{pin_txt}
                </div>
                <div><span class="{stage_cls}">{room.game_phase}</span></div>
            </div>
            """)
        with top_c2:
            if st.button("🚪 Lobby", use_container_width=True):
                st.session_state.active_room_id = None
                st.query_params.clear()
                st.rerun()

        # Waiting Room State
        if room.game_phase == 'WAITING_FOR_PLAYERS':
            seated_h = [p for p in room.players if p['is_human'] and p['token'] is not None]
            roster_badges = "".join([
                f"<span style='display:inline-block; margin:4px; padding:4px 10px; border-radius:8px; "
                f"background:{'#14532d' if (p['token'] or not p['is_human']) else '#1e293b'}; "
                f"border:1px solid {'#22c55e' if p['token'] else ('#38bdf8' if not p['is_human'] else '#64748b')}; font-size:13px;'>"
                f"Seat #{p['id'] + 1}: <b>{p['name']}</b></span>"
                for p in room.players
            ])
            st.html(f"""
            <div style="background: rgba(15, 23, 42, 0.95); border: 2px solid #eab308; border-radius: 14px; padding: 20px 24px; margin: 12px auto; max-width: 920px; text-align: center;">
                <h3 style="color: #facc15; margin: 0 0 8px 0;">⏳ Waiting for Friends — Room Code: <span style="letter-spacing:2px; font-family:monospace; background:#09111a; padding:4px 14px; border-radius:8px; border:1px solid #facc15;">{room_id}</span></h3>
                <p style="font-size: 14px; color: #e2e8f0; margin-bottom: 10px;">
                    Connected Humans: <b>{len(seated_h)} / {room.target_humans}</b> &nbsp;•&nbsp; Share your browser URL (<code>?room={room_id}</code>) or Room Code with friends!
                </p>
                <div style="margin-top:8px;">{roster_badges}</div>
            </div>
            """)
            if my_player and my_player['id'] == 0:
                _, btn_mid, _ = st.columns([1.5, 2, 1.5])
                with btn_mid:
                    st.button(
                        "🃏 Start Now (Fill Open Human Seats with AI)",
                        type="primary",
                        use_container_width=True,
                        key=f"start_ai_{room_id}",
                        on_click=room.fill_open_seats_with_ai
                    )
            return

        # ----------------------------------------------------------------------
        # MAIN LANDSCAPE CASINO SPLIT: Left Felt Table (73%) + Right Side HUD (27%)
        # ----------------------------------------------------------------------
        col_felt, col_side = st.columns([2.85, 1.05], gap="small")

        with col_felt:
            current_actor = room.get_current_actor()
            n_players = len(room.players)
            sb_seat = room.dealer_pos if n_players == 2 else (room.dealer_pos + 1) % n_players
            bb_seat = (room.dealer_pos + 1) % n_players if n_players == 2 else (room.dealer_pos + 2) % n_players

            def render_pod(p, is_hero_pod=False):
                is_me = (my_player is not None and p['id'] == my_player['id'])
                is_actor = (room.game_phase not in ['SHOWDOWN', 'WAITING_FOR_PLAYERS'] and p['id'] == room.current_actor_idx)
                is_folded = p['folded']
                show_cards = (is_me or (room.game_phase == 'SHOWDOWN' and not is_folded))

                cls = "player-pod"
                if is_me or is_hero_pod:
                    cls += " pod-hero"
                if is_folded:
                    cls += " pod-folded"
                elif is_actor:
                    cls += " pod-active"

                pucks = ""
                if p['id'] == room.dealer_pos:
                    pucks += '<span class="dealer-puck" title="Dealer">D</span>'
                if p['id'] == sb_seat:
                    pucks += '<span style="font-size:9px;background:#334155;color:#cbd5e1;padding:1px 4px;border-radius:4px;margin-right:3px;">SB</span>'
                elif p['id'] == bb_seat:
                    pucks += '<span style="font-size:9px;background:#334155;color:#cbd5e1;padding:1px 4px;border-radius:4px;margin-right:3px;">BB</span>'

                badge_cls = "human" if p['is_human'] else ("rf" if 'Random Forest' in p['family'] else "dqn")
                badge_label = "YOU" if is_me else ("Human" if p['is_human'] else ("RF" if 'Random Forest' in p['family'] else "DQN"))

                use_small = not (is_me or is_hero_pod)
                c_html = "".join([card_to_html(c, hidden=(not show_cards), small=use_small) for c in p['hole']]) if p['hole'] else ""

                # Active Clock Directly on Active Player's Pod
                clock_html = ""
                if is_actor and not is_folded:
                    pct = max(0, min(100, int((remaining / float(TURN_TIMEOUT_SECONDS)) * 100)))
                    state_lbl = "YOUR TURN" if is_me else ("DECIDING..." if not p['is_human'] else "THINKING")
                    clock_html = f"""
                    <div class="pod-clock-wrap">
                        <div class="pod-clock-text" style="color:{timer_color};">
                            <span>⏱️ {state_lbl}</span>
                            <span>{remaining}s / 60s</span>
                        </div>
                        <div class="pod-clock-bar-bg">
                            <div class="pod-clock-bar-fill" style="width:{pct}%; background:{timer_color};"></div>
                        </div>
                    </div>
                    """

                act_tag = f'<div class="seat-last-act">{p["last_action"]}</div>' if p.get('last_action') else ""
                p_label = f"👤 {p['name']}" if is_me else p['name']

                return f"""
                <div class="{cls}">
                    <div style="white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">
                        {pucks}<b>{p_label}</b> <span class="badge-{badge_cls}">{badge_label}</span>
                    </div>
                    <div style="font-size:12px; margin-top:2px;">
                        <span style="color:#4ade80; font-weight:800;">${p['chips']:,}</span>
                        <span style="color:#94a3b8;"> | Bet: ${p['current_bet']}</span>
                    </div>
                    <div style="margin-top:4px;">{c_html}</div>
                    {act_tag}
                    {clock_html}
                </div>
                """

            top_players, left_player, right_player = split_clockwise_seats(room.players, my_player)
            top_pods_html = "".join([f'<div style="flex:1; max-width:210px;">{render_pod(p)}</div>' for p in top_players])
            left_pod_html = render_pod(left_player) if left_player else ""
            right_pod_html = render_pod(right_player) if right_player else ""
            hero_pod_html = render_pod(my_player, is_hero_pod=True) if my_player else ""

            # Community Cards
            comm = room.community_cards
            comm_html = "".join([card_to_html(c) for c in comm]) if comm else ""
            for _ in range(5 - len(comm)):
                comm_html += '<div class="card-slot-empty"></div>'

            # Center Action Banner State
            ca = room.center_action
            tone_cls_map = {
                "fold": "banner-fold",
                "call": "banner-call",
                "raise": "banner-raise",
                "win": "banner-win",
                "info": "banner-info"
            }
            banner_cls = tone_cls_map.get(ca.get("tone", "info"), "banner-info")
            sub_html = f'<div class="center-action-sub">{ca["sub"]}</div>' if ca.get("sub") else ""

            full_felt_html = f"""
            <div class="felt-table">
                <div style="display:flex; justify-content:space-evenly; align-items:flex-start; gap:6px; margin-bottom:8px; flex-wrap:nowrap;">
                    {top_pods_html}
                </div>
                <div style="display:flex; align-items:center; justify-content:space-between; gap:8px; margin:4px 0;">
                    <div class="felt-side-slot">{left_pod_html}</div>
                    <div class="felt-center-slot center-arena">
                        <div>
                            <div class="pot-chip-pill">🏆 POT: ${room.pot:,}</div>
                            <span class="bet-level-tag">To Match: ${room.current_highest_bet:,}</span>
                        </div>
                        <div style="white-space:nowrap;">{comm_html}</div>
                        <div class="center-action-banner {banner_cls}">
                            <div class="center-action-main">{ca.get("text", "")}</div>
                            {sub_html}
                        </div>
                    </div>
                    <div class="felt-side-slot">{right_pod_html}</div>
                </div>
                <div style="display:flex; justify-content:center; align-items:center; margin-top:8px;">
                    {hero_pod_html}
                </div>
            </div>
            """
            st.html(full_felt_html)

            # Bottom Action Dock (Instant on_click callbacks — zero rerun double-render delay)
            def _cb_raise(rm, pid, sl_key, fallback_amt):
                amt = int(st.session_state.get(sl_key, fallback_amt))
                rm.handle_player_action(pid, 'raise', raise_amt=amt)

            is_my_turn = (
                my_player is not None
                and current_actor is not None
                and current_actor['id'] == my_player['id']
                and room.game_phase not in ['SHOWDOWN', 'WAITING_FOR_PLAYERS']
            )

            if room.game_phase == 'SHOWDOWN':
                _, d_mid, _ = st.columns([1.2, 2.2, 1.2])
                with d_mid:
                    st.button(
                        "🃏 DEAL NEXT HAND",
                        type="primary",
                        use_container_width=True,
                        key=f"next_hand_{room_id}_{room.hand_num}",
                        on_click=room.deal_new_hand
                    )
            elif is_my_turn:
                to_call = min(max(0, room.current_highest_bet - my_player['current_bet']), my_player['chips'])
                min_r = room.current_highest_bet + room.bb
                max_r = my_player['chips'] + my_player['current_bet']
                turn_key_prefix = f"{room_id}_{room.hand_num}_{room.version}_{my_player['id']}"

                b1, b2, b3, b4 = st.columns([1.0, 1.3, 2.4, 1.2])
                with b1:
                    st.button(
                        "🔴 FOLD",
                        disabled=my_player['folded'],
                        use_container_width=True,
                        key=f"fold_{turn_key_prefix}",
                        on_click=room.handle_player_action,
                        args=(my_player['id'], 'fold')
                    )
                with b2:
                    if to_call == 0:
                        call_lbl = "🟢 CHECK"
                    elif to_call >= my_player['chips']:
                        call_lbl = f"🔥 CALL ALL-IN (${to_call})"
                    else:
                        call_lbl = f"🟢 CALL (${to_call})"
                    st.button(
                        call_lbl,
                        disabled=my_player['folded'],
                        use_container_width=True,
                        key=f"call_{turn_key_prefix}",
                        on_click=room.handle_player_action,
                        args=(my_player['id'], 'check_call')
                    )
                with b3:
                    if max_r >= min_r and my_player['chips'] > to_call:
                        step_sz = max(5, min(10, max_r - min_r)) if max_r > min_r else 1
                        slider_key = f"r_sl_{room_id}_{room.hand_num}_{room.current_highest_bet}_{my_player['id']}"
                        if max_r > min_r:
                            raise_val = st.slider(
                                "Raise Total ($)",
                                min_value=int(min_r),
                                max_value=int(max_r),
                                step=int(step_sz),
                                value=int(min_r),
                                key=slider_key,
                                label_visibility="collapsed"
                            )
                        else:
                            raise_val = int(min_r)
                        st.button(
                            f"🟡 RAISE TO ${raise_val}",
                            type="primary",
                            use_container_width=True,
                            key=f"raise_{turn_key_prefix}",
                            on_click=_cb_raise,
                            args=(room, my_player['id'], slider_key, int(min_r))
                        )
                    else:
                        st.button("🟡 RAISE (N/A)", disabled=True, use_container_width=True)
                with b4:
                    if my_player['chips'] > 0:
                        all_in_total = my_player['chips'] + my_player['current_bet']
                        st.button(
                            f"🔥 ALL-IN (${all_in_total})",
                            use_container_width=True,
                            key=f"allin_{turn_key_prefix}",
                            on_click=room.handle_player_action,
                            args=(my_player['id'], 'all_in')
                        )
                    else:
                        st.button("🔥 ALL-IN", disabled=True, use_container_width=True)
            else:
                actor_name = current_actor['name'] if current_actor else "Opponent"
                status_prefix = "🤖 AI Thinking" if (current_actor and not current_actor['is_human']) else "⏳ Waiting for"
                st.info(f"{status_prefix}: **{actor_name}** — 60s Clock: **{remaining}s** remaining")

        # ----------------------------------------------------------------------
        # RIGHT PANEL: CHIP LEADERBOARD & LIVE ACTION LOG (Single-DOM HTML for 0ms lag)
        # ----------------------------------------------------------------------
        with col_side:
            medals = {0: '🥇', 1: '🥈', 2: '🥉'}
            sorted_p = sorted(room.players, key=lambda p: p['chips'], reverse=True)
            rows_html = ""
            for idx, p in enumerate(sorted_p):
                net = p['chips'] - p['total_buyin']
                net_col = "#4ade80" if net >= 0 else "#f87171"
                net_str = f"+${net:,}" if net >= 0 else f"-${abs(net):,}"
                rank_lbl = medals.get(idx, f"#{idx + 1}")
                role_lbl = "Human" if p['is_human'] else ("RF" if 'Random Forest' in p['family'] else "DQN")
                active_mark = "⭐ " if (room.game_phase != 'SHOWDOWN' and p['id'] == room.current_actor_idx) else ""
                rows_html += (
                    f"<tr style='border-bottom:1px solid #1e293b;'>"
                    f"<td style='padding:5px 4px;'>{rank_lbl}</td>"
                    f"<td style='padding:5px 4px; font-weight:700;'>{active_mark}{p['name']}<br><span style='font-size:10px;color:#94a3b8;font-weight:400;'>{role_lbl} • {p['wins']}W</span></td>"
                    f"<td style='padding:5px 4px; text-align:right; font-weight:700; color:#f8fafc;'>${p['chips']:,}<br><span style='font-size:10px;color:{net_col};'>{net_str}</span></td>"
                    f"</tr>"
                )
            st.html(f"""
            <div class="side-panel-card">
                <div class="side-panel-title">🏆 Chip Standings</div>
                <table style="width:100%; border-collapse:collapse; font-size:12px; color:#e2e8f0;">
                    <thead>
                        <tr style="color:#94a3b8; font-size:10px; text-transform:uppercase; border-bottom:1px solid #334155;">
                            <th style="text-align:left; padding:3px 4px;">#</th>
                            <th style="text-align:left; padding:3px 4px;">Player</th>
                            <th style="text-align:right; padding:3px 4px;">Stack / Net</th>
                        </tr>
                    </thead>
                    <tbody>{rows_html}</tbody>
                </table>
            </div>
            """)

            feed_items = "".join([
                f"<div style='font-size:12px; padding:4px 2px; border-bottom:1px solid rgba(255,255,255,0.07); color:#e2e8f0;'>{item}</div>"
                for item in reversed(room.action_log[-25:])
            ])
            st.html(f"""
            <div class="side-panel-card">
                <div class="side-panel-title">📜 Hand Action Feed</div>
                <div style="max-height:270px; overflow-y:auto; padding-right:4px;">
                    {feed_items}
                </div>
            </div>
            """)

    render_live_table(st.session_state.active_room_id)
