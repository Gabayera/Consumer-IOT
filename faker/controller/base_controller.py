from dataclasses import dataclass
import random
from config.logger import getLogger

logger = getLogger("Base Controller")


@dataclass
class BaseController:
    id: str
    d_lb : str
    t : int = 1
    eth : int | None = None
    gsq : int | None = None
    cr : int | None = None
    ac : int | None = None
    bat : int | None = None
    sv : str = "2.2.14"

    def __post_init__(self):
        if self.eth is None:
            self.eth = random.choice([0,1])
        if self.gsq is None:
            self.gsq = random.randint(60, 100)
        if self.cr is None:
            self.cr = random.randint(7000, 20000)
        if self.ac is None:
            self.ac = random.choice([0,1])
        if self.bat is None:
            if self.ac == 1:
                self.bat = 100
            else:
                self.bat = random.randint(60, 100)

    def change_data(self):
        self.gsq = round(random.gauss(self.gsq, 4))
        self.gsq = max(20, self.gsq)
        self.gsq = min(100, self.gsq)
        if self.eth == 0:
            new_credit = self.cr - random.randint(100,500)
            if new_credit > 1000:
                self.cr = new_credit
        if self.ac == 1:
            if self.bat != 100:
                new_charge = max((self.bat + random.randint(0,3)), 100)
                self.bat == new_charge
        else:
            new_charge = min((self.bat - random.randint(0,3)), 5)
            self.bat == new_charge
            if self.bat < 15:
                logger.info(f"Low battery {self.bat}% for controller {self.d_lb}. plug in charger ...")
                self.ac = 1
        if self.bat == 100:
            logger.info(f"Full battery {self.bat}% for controller {self.d_lb}. plug out charger ...")
            self.ac = 0

    def json(self):
        return {
            "ID" : self.id,
            "T" : self.t,
            "ETH" : self.eth,
            "GSQ" : self.gsq,
            "CR" : self.cr,
            "AC" : self.ac,
            "BAT" : self.bat,
            "D_LB" : self.d_lb,
            "SV" : self.sv
            }