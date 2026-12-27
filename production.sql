SELECT well,month,round(sum(o),2) oil,round(sum(g),2) gas,round(sum(w),2) water
FROM daily GROUP BY well,month ORDER BY well,month;
