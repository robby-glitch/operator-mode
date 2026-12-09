# My first principles — written BEFORE reading STORY-READ §2–§3

Written 2026-11-17 by Fable, before opening the page under review. All [I] (inferred), no data.

## Who is on the field
| player | what they hold | what FORCES them |
|---|---|---|
| option writers (prop, FPI, big retail sellers) | short gamma near ATM, mostly weekly | margin + loss on the short strike. They defend a strike by selling more / selling futures against it, and they are FORCED to cover (buy back option or buy fut) only when price goes THROUGH the strike far enough. Cover = same direction as the move = fuel. |
| writers' delta hedge | futures against short options | short-gamma hedge buys high / sells low -> amplifies a break. Long-gamma hedge (rare for the street here, since retail is the buyer) dampens. |
| retail option buyers | long premium, bleeding theta | time. They cannot wait. A quiet 30 min is a loss for them; they exit into quiet, which pays the writer. They chase breakouts late = exit liquidity. |
| futures positional (FII, prop) | directional inventory | VWAP of their own entry, margin, day's stops. Trapped inventory beyond a level = the fuel of a trend. |
| stops | resting market orders beyond swing highs/lows, day high/low, round strikes | price. A stop is a forced market order: it is liquidity for whoever wants size. |
| market makers / HFT | flat inventory | inventory limits. They lean against small flow (rotation) and step away from large one-way flow (trend). |

## Why price rotates most of the day
1. Most flow is two-sided and small; MMs and writers absorb it. Nobody is forced.
2. Writers earn theta only if price stays between their strikes, and they have the size to lean on both sides. Short straddle/strangle inventory = a box.
3. VWAP is where the day's volume was done = average inventory cost. Away from VWAP, one side is in profit and books (pull back to value); the other side is in loss but not yet forced.
4. So default state = balance around value. Extension from VWAP with no forced player = fade back to value.

## Why it trends sometimes
A trend needs a FORCED player, continuously re-supplied:
1. Price leaves the writers' box -> the losing side's writers cover (OI falls on that side, premium jumps) and the winning side writes fresh behind price (OI builds behind = the front moves). "Front moves with price" = trend; "front stands still while price extends" = stretch that will be faded.
2. Futures inventory trapped on the wrong side of VWAP, VWAP itself sloping, pullbacks stop short of VWAP.
3. Stops fire in sequence (each swing break feeds the next).
A trend day = value (VWAP) migrates. A rotation day = value stays, price oscillates around it.

## What a turn is, in forced-flow terms
1. LOCATION: price is far from value (in sigma of VWAP) AND at a place where the opposing writers have real size (a front).
2. THE ATTACKER RUNS OUT: aggressive flow in the direction of the move peaks and stops producing price (effort without result). Exhaustion is the ATTACKER's state.
3. THE DEFENDER ANSWERS: opposite aggressive flow appears, or writers add on the threatened strike (OI up on the defended side) rather than cover.
4. PRICE CONFIRMS: failure to make a new extreme; close back inside.
5. INVENTORY FLIPS: late chasers are trapped; their exit is the fuel back toward VWAP.
6. Labels (FADE, THAKAN, etc.) come last; they are names for 1–5, not causes.

## What kills a fade
- writers on the threatened side COVER (OI drops there) while the other side writes behind price = front moved = trend.
- VWAP starts chasing price (value migrating).
- second push makes a new extreme on rising flow.

## What "quiet" is
OI flat + no big prints + small bars = nobody is forced. For a position already in profit toward VWAP, quiet is neutral-to-good for a seller (theta), bad for a buyer (theta). Quiet is not confirmation and not break; but quiet has a clock for a buyer and none for a seller. A method that treats quiet identically for both expressions is missing a piece.

## Things I expect a good method to get right (my checklist for the review)
1. Separates cause (flow, same bar) from effect (OI, lagging 1–3 min in the chain snapshot).
2. Uses only data available at the minute (footprint mark = bar end + 5 min).
3. States the killer BEFORE entry, in price/OI terms that can be read mechanically.
4. Distinguishes fade-to-value (target = VWAP, finite) from trend (target open, trail).
5. Says what a full day with zero valid signals looks like (the method must be able to say "nothing today").
6. Not graded on days it was built on.
