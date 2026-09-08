"""Finite material inventory partition, not spool dynamics or elastic payout.

Material parcels keep their inventories unchanged while cuts move. This
isolates storage bookkeeping from deformation and external work updates.
"""
from dataclasses import dataclass
import hashlib
import json
from . import stage12a3_transport as t


@dataclass(frozen=True)
class MaterialBook:
    ds: float
    cells: tuple
    active_start: float
    active_end: float

    def __post_init__(self):
        object.__setattr__(self,'ds',t.p.finite(self.ds,'reference cell length',positive=True))
        object.__setattr__(self,'cells',tuple(self.cells))
        if not self.cells or any(not isinstance(c,t.Cell) for c in self.cells): raise t.p.EnergyError('material cells required')
        t.p.finite(self.length,'total reference length',positive=True)
        for name in ('active_start','active_end'):
            object.__setattr__(self,name,t.p.finite(getattr(self,name),name,nonnegative=True))
        if not 0<=self.active_start<=self.active_end<=self.length: raise t.p.EnergyError('active cuts exceed finite material inventory')

    @property
    def length(self): return self.ds*len(self.cells)

    def inventory(self,lo,hi):
        lo=t.p.finite(lo,'lower cut',nonnegative=True); hi=t.p.finite(hi,'upper cut',nonnegative=True)
        if not lo<=hi<=self.length: raise t.p.EnergyError('invalid material interval')
        sums=[0.]*6
        for i,cell in enumerate(self.cells):
            # Use shared cell boundaries, including the exact total endpoint.
            fraction=max(0.,min(hi,(i+1)*self.ds)-max(lo,i*self.ds))/self.ds
            for k,value in enumerate(cell.values): sums[k]+=fraction*value
        return tuple(sums)

    def partitions(self):
        return {'upstream':self.inventory(0,self.active_start),
                'active':self.inventory(self.active_start,self.active_end),
                'downstream':self.inventory(self.active_end,self.length)}

    def move_cuts(self,start,end):
        new=MaterialBook(self.ds,self.cells,start,end)
        old_parts=self.partitions(); new_parts=new.partitions()
        transfers={name:tuple(b-a for a,b in zip(old_parts[name],new_parts[name])) for name in old_parts}
        return new,transfers

    def snapshot(self):
        payload={'version':1,'ds':self.ds,'cells':[list(c.values) for c in self.cells],
                 'active_start':self.active_start,'active_end':self.active_end}
        encoded=json.dumps(payload,sort_keys=True,separators=(',',':'),allow_nan=False)
        return {'payload':payload,'sha256':hashlib.sha256(encoded.encode()).hexdigest()}

    @classmethod
    def restore(cls,snapshot):
        try:
            if set(snapshot)!={'payload','sha256'}: raise ValueError()
            payload=snapshot['payload']
            if set(payload)!={'version','ds','cells','active_start','active_end'} or type(payload['version']) is not int or payload['version']!=1: raise ValueError()
            encoded=json.dumps(payload,sort_keys=True,separators=(',',':'),allow_nan=False)
            if hashlib.sha256(encoded.encode()).hexdigest()!=snapshot['sha256']: raise ValueError()
            if any(len(row)!=6 for row in payload['cells']): raise ValueError()
            cells=tuple(t.Cell(row[0],row[1:4],row[4],row[5]) for row in payload['cells'])
            return cls(payload['ds'],cells,payload['active_start'],payload['active_end'])
        except (KeyError,TypeError,ValueError,OverflowError) as exc:
            raise t.p.EnergyError('invalid or corrupted material snapshot') from exc
